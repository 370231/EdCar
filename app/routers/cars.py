from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..config import settings
from ..constants import BODY_TYPES, BRANDS, DISTRICTS, TRANSMISSIONS
from ..database import get_db
from ..images import delete_image, save_image
from ..models import Car, CarImage
from ..security import Forbidden, require_user
from ..templating import flash, render
from ..utils import to_int

router = APIRouter()

MAX_IMAGES = settings.max_images


def _owned_car(car_id: int, user, db: Session) -> Car:
    car = db.get(Car, car_id)
    if car is None:
        raise HTTPException(status_code=404)
    if car.user_id != user.id and user.role != "admin":
        raise Forbidden()
    return car


def _read_form(
    title: str,
    brand: str,
    model: str,
    year: str,
    price: str,
    mileage: str,
    engine_cc: str,
    transmission: str,
    body_type: str,
    district: str,
    description: str,
) -> tuple[dict, list[str]]:
    values = {
        "title": title.strip(),
        "brand": brand.strip(),
        "model": model.strip(),
        "year": year.strip(),
        "price": price.strip().replace(",", ""),
        "mileage": mileage.strip().replace(",", ""),
        "engine_cc": engine_cc.strip().replace(",", ""),
        "transmission": transmission.strip(),
        "body_type": body_type.strip(),
        "district": district.strip(),
        "description": description.strip(),
    }
    errors: list[str] = []

    if not (4 <= len(values["title"]) <= 80):
        errors.append("標題請填 4 至 80 個字。")
    if values["brand"] not in BRANDS:
        errors.append("請選擇品牌。")
    if not values["model"]:
        errors.append("請填寫車型。")

    year_value = to_int(values["year"])
    if year_value is None or not (1980 <= year_value <= 2027):
        errors.append("年份請填 1980 至 2027。")

    price_value = to_int(values["price"])
    if price_value is None or not (1000 <= price_value <= 10_000_000):
        errors.append("價錢請填 HK$1,000 至 HK$10,000,000。")

    mileage_value = to_int(values["mileage"])
    if mileage_value is None or not (0 <= mileage_value <= 2_000_000):
        errors.append("里數請填 0 至 2,000,000 公里。")

    engine_value = to_int(values["engine_cc"], 0)
    if engine_value is None or not (0 <= engine_value <= 10_000):
        errors.append("排氣量請填 0 至 10,000 cc。")

    if values["transmission"] not in TRANSMISSIONS:
        errors.append("請選擇波箱。")
    if values["body_type"] not in BODY_TYPES:
        errors.append("請選擇車身類型。")
    if values["district"] not in DISTRICTS:
        errors.append("請選擇地區。")
    if len(values["description"]) < 10:
        errors.append("車輛描述至少 10 個字。")
    if len(values["description"]) > 4000:
        errors.append("車輛描述不可超過 4000 個字。")

    data = {
        "title": values["title"],
        "brand": values["brand"],
        "model": values["model"],
        "year": year_value,
        "price": price_value,
        "mileage": mileage_value,
        "engine_cc": engine_value,
        "transmission": values["transmission"],
        "body_type": values["body_type"],
        "district": values["district"],
        "description": values["description"],
    }
    return data, errors


def _form_context(car: Car | None, values: dict, errors: list[str]) -> dict:
    return {
        "car": car,
        "values": values,
        "errors": errors,
        "brands": BRANDS,
        "districts": DISTRICTS,
        "transmissions": TRANSMISSIONS,
        "body_types": BODY_TYPES,
        "max_images": MAX_IMAGES,
    }


def _save_uploads(files: list[UploadFile], start_order: int) -> list[CarImage]:
    saved: list[CarImage] = []
    for index, upload in enumerate(files):
        if not upload or not upload.filename:
            continue
        filename = save_image(upload)
        saved.append(CarImage(filename=filename, sort_order=start_order + index))
    return saved


@router.get("/sell")
def sell_page(request: Request, user=Depends(require_user)):
    values = {
        "title": "",
        "brand": "",
        "model": "",
        "year": "",
        "price": "",
        "mileage": "",
        "engine_cc": "",
        "transmission": "自動波",
        "body_type": "房車",
        "district": "",
        "description": "",
    }
    return render(
        request,
        "cars/form.html",
        _form_context(None, values, []),
        user=user,
    )


@router.post("/sell")
def sell_submit(
    request: Request,
    title: str = Form(""),
    brand: str = Form(""),
    model: str = Form(""),
    year: str = Form(""),
    price: str = Form(""),
    mileage: str = Form(""),
    engine_cc: str = Form(""),
    transmission: str = Form(""),
    body_type: str = Form(""),
    district: str = Form(""),
    description: str = Form(""),
    images: list[UploadFile] = File(default=[]),
    db: Session = Depends(get_db),
    user=Depends(require_user),
):
    data, errors = _read_form(
        title, brand, model, year, price, mileage, engine_cc,
        transmission, body_type, district, description,
    )

    uploads = [f for f in images if f and f.filename]
    if len(uploads) > MAX_IMAGES:
        errors.append(f"最多只可上載 {MAX_IMAGES} 張圖片。")

    if errors:
        return render(
            request,
            "cars/form.html",
            _form_context(None, data, errors),
            status_code=400,
            user=user,
        )

    car = Car(user_id=user.id, status="pending", **data)
    db.add(car)
    db.flush()

    try:
        car.images = _save_uploads(uploads, 0)
    except HTTPException as exc:
        for image in car.images:
            delete_image(image.filename)
        db.rollback()
        return render(
            request,
            "cars/form.html",
            _form_context(None, data, [exc.detail]),
            status_code=400,
            user=user,
        )

    db.commit()
    flash(request, "已提交刊登，管理員審核後便會公開。")
    return RedirectResponse("/my", status_code=303)


@router.get("/my")
def my_listings(
    request: Request,
    db: Session = Depends(get_db),
    user=Depends(require_user),
):
    cars = db.scalars(
        select(Car)
        .where(Car.user_id == user.id)
        .options(selectinload(Car.images))
        .order_by(Car.created_at.desc())
    ).all()
    return render(request, "my_listings.html", {"cars": cars}, user=user)


@router.get("/my/{car_id}/edit")
def edit_page(
    car_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user=Depends(require_user),
):
    car = _owned_car(car_id, user, db)
    values = {
        "title": car.title,
        "brand": car.brand,
        "model": car.model,
        "year": str(car.year),
        "price": str(car.price),
        "mileage": str(car.mileage),
        "engine_cc": str(car.engine_cc),
        "transmission": car.transmission,
        "body_type": car.body_type,
        "district": car.district,
        "description": car.description,
    }
    return render(
        request,
        "cars/form.html",
        _form_context(car, values, []),
        user=user,
    )


@router.post("/my/{car_id}/edit")
def edit_submit(
    car_id: int,
    request: Request,
    title: str = Form(""),
    brand: str = Form(""),
    model: str = Form(""),
    year: str = Form(""),
    price: str = Form(""),
    mileage: str = Form(""),
    engine_cc: str = Form(""),
    transmission: str = Form(""),
    body_type: str = Form(""),
    district: str = Form(""),
    description: str = Form(""),
    delete_images: list[int] = Form(default=[]),
    images: list[UploadFile] = File(default=[]),
    db: Session = Depends(get_db),
    user=Depends(require_user),
):
    car = _owned_car(car_id, user, db)
    data, errors = _read_form(
        title, brand, model, year, price, mileage, engine_cc,
        transmission, body_type, district, description,
    )

    remove_ids = set(delete_images)
    kept = [image for image in car.images if image.id not in remove_ids]
    uploads = [f for f in images if f and f.filename]

    if len(kept) + len(uploads) > MAX_IMAGES:
        errors.append(f"最多只可保留 {MAX_IMAGES} 張圖片。")

    if errors:
        return render(
            request,
            "cars/form.html",
            _form_context(car, data, errors),
            status_code=400,
            user=user,
        )

    for image in car.images:
        if image.id in remove_ids:
            delete_image(image.filename)
            db.delete(image)

    start_order = max([image.sort_order for image in kept], default=-1) + 1
    try:
        for offset, upload in enumerate(uploads):
            car.images.append(
                CarImage(filename=save_image(upload), sort_order=start_order + offset)
            )
    except HTTPException as exc:
        db.rollback()
        return render(
            request,
            "cars/form.html",
            _form_context(car, data, [exc.detail]),
            status_code=400,
            user=user,
        )

    for key, value in data.items():
        setattr(car, key, value)
    car.status = "pending"
    car.reject_reason = ""

    db.commit()
    flash(request, "已更新刊登，修改後需要重新審核。")
    return RedirectResponse("/my", status_code=303)


@router.post("/my/{car_id}/sold")
def mark_sold(
    car_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user=Depends(require_user),
):
    car = _owned_car(car_id, user, db)
    car.status = "sold"
    db.commit()
    flash(request, "已標記為售出。")
    return RedirectResponse("/my", status_code=303)


@router.post("/my/{car_id}/delete")
def delete_car(
    car_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user=Depends(require_user),
):
    car = _owned_car(car_id, user, db)
    for image in car.images:
        delete_image(image.filename)
    db.delete(car)
    db.commit()
    flash(request, "已刪除刊登。")
    return RedirectResponse("/my", status_code=303)
