from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User
from ..security import current_user, hash_password, verify_password
from ..templating import flash, render
from ..utils import is_valid_email, safe_next

router = APIRouter()


@router.get("/register")
def register_page(
    request: Request,
    next: str = "/",
    db: Session = Depends(get_db),
    user=Depends(current_user),
):
    if user:
        return RedirectResponse("/", status_code=303)
    return render(
        request,
        "auth/register.html",
        {"next": safe_next(next), "form": {}, "error": ""},
        user=user,
    )


@router.post("/register")
def register_submit(
    request: Request,
    email: str = Form(""),
    name: str = Form(""),
    phone: str = Form(""),
    password: str = Form(""),
    password2: str = Form(""),
    next: str = Form("/"),
    db: Session = Depends(get_db),
    user=Depends(current_user),
):
    email = email.strip().lower()
    name = name.strip()
    phone = phone.strip()
    form = {"email": email, "name": name, "phone": phone}

    error = ""
    if not name:
        error = "請填寫稱呼。"
    elif not is_valid_email(email):
        error = "請輸入有效的電郵地址。"
    elif len(password) < 8:
        error = "密碼至少需要 8 個字元。"
    elif password != password2:
        error = "兩次輸入的密碼不一致。"
    elif db.scalar(select(User).where(User.email == email)):
        error = "這個電郵已被註冊。"

    if error:
        return render(
            request,
            "auth/register.html",
            {"next": safe_next(next), "form": form, "error": error},
            status_code=400,
            user=user,
        )

    account = User(
        email=email,
        name=name,
        phone=phone,
        password_hash=hash_password(password),
    )
    db.add(account)
    db.commit()
    db.refresh(account)

    request.session.clear()
    request.session["user_id"] = account.id
    flash(request, f"歡迎加入，{account.name}！")
    return RedirectResponse(safe_next(next), status_code=303)


@router.get("/login")
def login_page(
    request: Request,
    next: str = "/",
    db: Session = Depends(get_db),
    user=Depends(current_user),
):
    if user:
        return RedirectResponse("/", status_code=303)
    return render(
        request,
        "auth/login.html",
        {"next": safe_next(next), "form": {}, "error": ""},
        user=user,
    )


@router.post("/login")
def login_submit(
    request: Request,
    email: str = Form(""),
    password: str = Form(""),
    next: str = Form("/"),
    db: Session = Depends(get_db),
    user=Depends(current_user),
):
    email = email.strip().lower()
    account = db.scalar(select(User).where(User.email == email))

    if account is None or not verify_password(password, account.password_hash):
        return render(
            request,
            "auth/login.html",
            {
                "next": safe_next(next),
                "form": {"email": email},
                "error": "電郵或密碼不正確。",
            },
            status_code=400,
            user=user,
        )

    request.session.clear()
    request.session["user_id"] = account.id
    flash(request, "已登入。")
    return RedirectResponse(safe_next(next), status_code=303)


@router.post("/logout")
def logout(request: Request, user=Depends(current_user)):
    request.session.clear()
    flash(request, "已登出。")
    return RedirectResponse("/", status_code=303)
