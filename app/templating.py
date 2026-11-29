from typing import Any

from fastapi import Request
from fastapi.templating import Jinja2Templates

from .config import BASE_DIR, settings
from .constants import STATUS_LABELS
from .utils import digits_only

templates = Jinja2Templates(directory=str(BASE_DIR / "app" / "templates"))

templates.env.filters["hkd"] = lambda value: f"HK${int(value or 0):,}"
templates.env.filters["comma"] = lambda value: f"{int(value or 0):,}"
templates.env.filters["phone_digits"] = digits_only
templates.env.globals["STATUS_LABELS"] = STATUS_LABELS


def flash(request: Request, message: str, kind: str = "ok") -> None:
    # 注意：Starlette 的 session 只追蹤頂層賦值，必須重新指派整個 list。
    items = list(request.session.get("flash", []))
    items.append({"message": message, "kind": kind})
    request.session["flash"] = items


def pop_flash(request: Request) -> list[dict]:
    return request.session.pop("flash", [])


def render(
    request: Request,
    name: str,
    context: dict[str, Any] | None = None,
    status_code: int = 200,
    user=None,
):
    ctx: dict[str, Any] = {
        "request": request,
        "user": user,
        "settings": settings,
        "flash_messages": pop_flash(request),
    }
    if context:
        ctx.update(context)
    return templates.TemplateResponse(request, name, ctx, status_code=status_code)
