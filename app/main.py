from contextlib import asynccontextmanager
from urllib.parse import quote

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from starlette.middleware.sessions import SessionMiddleware

from .config import BASE_DIR, settings
from .database import SessionLocal, init_db
from .models import User
from .routers import admin, auth, cars, favorites, pages
from .security import Forbidden, LoginRequired, hash_password
from .templating import render
from scripts.seed import seed


def ensure_admin() -> None:
    with SessionLocal() as db:
        exists = db.scalar(select(User).where(User.role == "admin"))
        if exists is None:
            db.add(
                User(
                    email=settings.admin_email.lower(),
                    name="管理員",
                    phone="",
                    role="admin",
                    password_hash=hash_password(settings.admin_password),
                )
            )
            db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    (BASE_DIR / "data").mkdir(parents=True, exist_ok=True)
    init_db()
    ensure_admin()
    if settings.seed_on_startup:
        seed()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.secret_key,
    max_age=settings.session_max_age,
    same_site="lax",
    https_only=settings.session_https_only,
)

app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "app" / "static"),
    name="static",
)
app.mount(
    "/uploads",
    StaticFiles(directory=settings.upload_dir),
    name="uploads",
)

app.include_router(pages.router)
app.include_router(auth.router)
app.include_router(cars.router)
app.include_router(favorites.router)
app.include_router(admin.router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.exception_handler(LoginRequired)
async def login_required_handler(request: Request, exc: LoginRequired):
    return RedirectResponse(
        f"/login?next={quote(exc.next_url)}",
        status_code=303,
    )


@app.exception_handler(Forbidden)
async def forbidden_handler(request: Request, exc: Forbidden):
    return render(
        request,
        "error.html",
        {"code": 403, "message": "你沒有權限執行這個操作。"},
        status_code=403,
    )
