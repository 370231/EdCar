from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from ..constants import STATUS_LABELS
from ..database import get_db
from ..images import delete_image
from ..models import Car
from ..security import require_admin
from ..templating import flash, render

router = APIRouter()


def _get_car(car_id: int, db: Session) -> Car:
    car = db.get(Car, car_id)
    if car is None:
        raise HTTPException(status_code=404)
    return car


@router.get("/admin")
def admin_page(
    request: Request,
    status: str = "pending",
    db: Session = Depends(get_db),
    user=Depends(require_admin),
):
    if status not in STATUS_LABELS:
        status = "pending"

    counts = {
        key: db.scalar(select(func.count(Car.id)).where(Car.status == key)) or 0
        for key in STATUS_LABELS
    }
    cars = db.scalars(
        select(Car)
        .where(Car.status == status)
        .options(selectinload(Car.images), selectinload(Car.owner))
        .order_by(Car.created_at.desc())
    ).all()

    return render(
        request,
        "admin/review.html",
        {
            "cars": cars,
            "counts": counts,
            "current_status": status,
            "status_labels": STATUS_LABELS,
        },
        user=user,
    )


@router.post("/admin/{car_id}/approve")
def approve(
    car_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user=Depends(require_admin),
):
    car = _get_car(car_id, db)
    car.status = "active"
    car.reject_reason = ""
    db.commit()
    flash(request, f"已通過「{car.title}」。")
    return RedirectResponse("/admin", status_code=303)


@router.post("/admin/{car_id}/reject")
def reject(
    car_id: int,
    request: Request,
    reason: str = Form(""),
    db: Session = Depends(get_db),
    user=Depends(require_admin),
):
    car = _get_car(car_id, db)
    reason = reason.strip()
    if not reason:
        flash(request, "請填寫拒絕原因。", "error")
        return RedirectResponse("/admin", status_code=303)
    car.status = "rejected"
    car.reject_reason = reason[:500]
    db.commit()
    flash(request, f"已拒絕「{car.title}」。")
    return RedirectResponse("/admin", status_code=303)


@router.post("/admin/{car_id}/unlist")
def unlist(
    car_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user=Depends(require_admin),
):
    car = _get_car(car_id, db)
    car.status = "unlisted"
    db.commit()
    flash(request, f"已下架「{car.title}」。")
    return RedirectResponse("/admin", status_code=303)


@router.post("/admin/{car_id}/delete")
def delete(
    car_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user=Depends(require_admin),
):
    car = _get_car(car_id, db)
    for image in car.images:
        delete_image(image.filename)
    db.delete(car)
    db.commit()
    flash(request, f"已刪除「{car.title}」。")
    return RedirectResponse("/admin", status_code=303)
