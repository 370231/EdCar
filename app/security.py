import bcrypt
from fastapi import Depends, Request
from sqlalchemy.orm import Session

from .database import get_db
from .models import User


class LoginRequired(Exception):
    def __init__(self, next_url: str = "/"):
        self.next_url = next_url


class Forbidden(Exception):
    pass


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def get_current_user(request: Request, db: Session) -> User | None:
    user_id = request.session.get("user_id")
    if not user_id:
        return None
    return db.get(User, user_id)


def current_user(
    request: Request, db: Session = Depends(get_db)
) -> User | None:
    return get_current_user(request, db)


def require_user(
    request: Request, db: Session = Depends(get_db)
) -> User:
    user = get_current_user(request, db)
    if user is None:
        raise LoginRequired(request.url.path)
    return user


def require_admin(
    request: Request, db: Session = Depends(get_db)
) -> User:
    user = require_user(request, db)
    if user.role != "admin":
        raise Forbidden()
    return user
