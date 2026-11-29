from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..database import get_db
from ..models import Car, Favorite
from ..security import require_user
from ..templating import flash, render
from ..utils import safe_next

router = APIRouter()


@router.get("/favorites")
def favorites_page(
    request: Request,
    db: Session = Depends(get_db),
    user=Depends(require_user),
):
    cars = db.scalars(
        select(Car)
        .join(Favorite, Favorite.car_id == Car.id)
        .where(Favorite.user_id == user.id)
        .options(selectinload(Car.images), selectinload(Car.owner))
        .order_by(Favorite.created_at.desc())
    ).all()
    return render(request, "favorites.html", {"cars": cars}, user=user)


@router.post("/favorites/{car_id}")
def toggle_favorite(
    car_id: int,
    request: Request,
    next: str = Form("/"),
    db: Session = Depends(get_db),
    user=Depends(require_user),
):
    car = db.get(Car, car_id)
    if car is None:
        raise HTTPException(status_code=404)

    favorite = db.get(Favorite, (user.id, car_id))
    if favorite:
        db.delete(favorite)
        flash(request, "已移除收藏。")
    else:
        db.add(Favorite(user_id=user.id, car_id=car_id))
        flash(request, "已加入收藏。")
    db.commit()

    return RedirectResponse(safe_next(next), status_code=303)
