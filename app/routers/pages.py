from math import ceil
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from ..config import settings
from ..constants import BODY_TYPES, BRANDS, DISTRICTS, SORTS, TRANSMISSIONS
from ..database import get_db
from ..models import Car, Favorite
from ..security import current_user
from ..templating import render
from ..utils import to_int

router = APIRouter()


def active_cars():
    return (
        select(Car)
        .where(Car.status == "active")
        .options(selectinload(Car.images), selectinload(Car.owner))
    )


@router.get("/")
def home(
    request: Request,
    db: Session = Depends(get_db),
    user=Depends(current_user),
):
    latest = db.scalars(active_cars().order_by(Car.created_at.desc()).limit(6)).all()
    brand_rows = db.execute(
        select(Car.brand, func.count(Car.id))
        .where(Car.status == "active")
        .group_by(Car.brand)
        .order_by(func.count(Car.id).desc())
        .limit(8)
    ).all()
    total_active = db.scalar(select(func.count(Car.id)).where(Car.status == "active")) or 0
    total_sold = db.scalar(select(func.count(Car.id)).where(Car.status == "sold")) or 0

    return render(
        request,
        "index.html",
        {
            "latest": latest,
            "brand_rows": brand_rows,
            "brands": BRANDS,
            "total_active": total_active,
            "total_sold": total_sold,
        },
        user=user,
    )


@router.get("/cars")
def car_list(
    request: Request,
    q: str = "",
    brand: str = "",
    district: str = "",
    transmission: str = "",
    body_type: str = "",
    min_price: str = "",
    max_price: str = "",
    min_year: str = "",
    sort: str = "newest",
    page: int = 1,
    db: Session = Depends(get_db),
    user=Depends(current_user),
):
    stmt = active_cars()
    q = (q or "").strip()[:80]

    if q:
        like = f"%{q}%"
        stmt = stmt.where(
            or_(
                Car.title.ilike(like),
                Car.brand.ilike(like),
                Car.model.ilike(like),
                Car.description.ilike(like),
            )
        )
    if brand in BRANDS:
        stmt = stmt.where(Car.brand == brand)
    if district in DISTRICTS:
        stmt = stmt.where(Car.district == district)
    if transmission in TRANSMISSIONS:
        stmt = stmt.where(Car.transmission == transmission)
    if body_type in BODY_TYPES:
        stmt = stmt.where(Car.body_type == body_type)

    price_min = to_int(min_price)
    price_max = to_int(max_price)
    if price_min is not None:
        stmt = stmt.where(Car.price >= price_min)
    if price_max is not None:
        stmt = stmt.where(Car.price <= price_max)

    year_min = to_int(min_year)
    if year_min:
        stmt = stmt.where(Car.year >= year_min)

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    pages = max(1, ceil(total / settings.page_size))
    page = min(max(1, page), pages)

    orders = {
        "price_asc": (Car.price.asc(),),
        "price_desc": (Car.price.desc(),),
        "year_desc": (Car.year.desc(),),
        "mileage_asc": (Car.mileage.asc(),),
        "newest": (Car.created_at.desc(),),
    }
    order = orders.get(sort, orders["newest"])

    cars = db.scalars(
        stmt.order_by(*order)
        .offset((page - 1) * settings.page_size)
        .limit(settings.page_size)
    ).all()

    params = {k: v for k, v in request.query_params.items() if k != "page" and v}
    base_qs = urlencode(params)

    filters = {
        "q": q,
        "brand": brand,
        "district": district,
        "transmission": transmission,
        "body_type": body_type,
        "min_price": min_price or "",
        "max_price": max_price or "",
        "min_year": min_year or "",
        "sort": sort if sort in SORTS else "newest",
    }

    return render(
        request,
        "cars/list.html",
        {
            "cars": cars,
            "total": total,
            "page": page,
            "pages": pages,
            "base_qs": base_qs,
            "filters": filters,
            "brands": BRANDS,
            "districts": DISTRICTS,
            "transmissions": TRANSMISSIONS,
            "body_types": BODY_TYPES,
            "sorts": SORTS,
            "years": list(range(2027, 1994, -1)),
        },
        user=user,
    )


@router.get("/cars/{car_id}")
def car_detail(
    car_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user=Depends(current_user),
):
    car = db.scalar(
        select(Car)
        .where(Car.id == car_id)
        .options(selectinload(Car.images), selectinload(Car.owner))
    )
    if car is None:
        raise HTTPException(status_code=404)

    is_owner = bool(user and car.user_id == user.id)
    is_admin = bool(user and user.role == "admin")
    if car.status != "active" and not (is_owner or is_admin):
        raise HTTPException(status_code=404)

    if car.status == "active" and not is_owner:
        car.views = (car.views or 0) + 1
        db.commit()

    favorited = bool(user and db.get(Favorite, (user.id, car.id)))

    related = db.scalars(
        active_cars()
        .where(Car.id != car.id, Car.brand == car.brand)
        .order_by(Car.created_at.desc())
        .limit(3)
    ).all()

    return render(
        request,
        "cars/detail.html",
        {
            "car": car,
            "is_owner": is_owner,
            "is_admin": is_admin,
            "favorited": favorited,
            "related": related,
        },
        user=user,
    )
