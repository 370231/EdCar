"""Export EdCar as a read-only static frontend for GitHub Pages."""

import shutil
import sys
import os
import re
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import SessionLocal
from app.main import app
from app.models import Car


BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "dist"
PROJECT_BASE = os.environ.get("STATIC_BASE_PATH", "/EdCar").rstrip("/")


def rewrite_links(html: str) -> str:
    replacements = {
        'href="/static/': f'href="{PROJECT_BASE}/static/',
        'src="/static/': f'src="{PROJECT_BASE}/static/',
        'src="/uploads/': f'src="{PROJECT_BASE}/uploads/',
        'href="/uploads/': f'href="{PROJECT_BASE}/uploads/',
        'href="/"': f'href="{PROJECT_BASE}/"',
        'action="/': 'action="#"',
        'href="/cars"': f'href="{PROJECT_BASE}/cars/"',
        'href="/login"': f'href="{PROJECT_BASE}/index.html"',
        'href="/register"': f'href="{PROJECT_BASE}/index.html"',
        'href="/sell"': f'href="{PROJECT_BASE}/index.html"',
        'href="/favorites"': f'href="{PROJECT_BASE}/index.html"',
        'href="/my"': f'href="{PROJECT_BASE}/index.html"',
        'href="/admin"': f'href="{PROJECT_BASE}/index.html"',
    }
    for old, new in replacements.items():
        html = html.replace(old, new)

    html = re.sub(
        r'href="/cars/(\d+)"',
        rf'href="{PROJECT_BASE}/cars/\1.html"',
        html,
    )
    html = re.sub(
        r'href="/login\?[^"]*"',
        f'href="{PROJECT_BASE}/index.html"',
        html,
    )
    html = re.sub(
        r'href="/cars\?([^"]*)"',
        rf'href="{PROJECT_BASE}/cars/index.html?\1"',
        html,
    )
    html = re.sub(
        r'href="/cars\?([^"]*)"',
        rf'href="{PROJECT_BASE}/cars/index.html?\1"',
        html,
    )
    return html


def add_demo_notice(html: str) -> str:
    notice = """
<div id="static-demo-notice" style="position:fixed;right:16px;bottom:16px;z-index:9999;max-width:280px;padding:12px 14px;border-radius:10px;background:#111827;color:#fff;box-shadow:0 8px 24px rgba(0,0,0,.22);font-size:14px">
  靜態展示版本：瀏覽、篩選及圖片可用；登入、放盤及資料庫功能稍後上線。
</div>
<script src="{PROJECT_BASE}/static/js/demo.js"></script>
</body>
""".replace("{PROJECT_BASE}", PROJECT_BASE)
    if "</body>" in html:
        html = html.replace("</body>", notice)
    return html


def write_page(path: Path, html: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    html = rewrite_links(html)
    html = add_demo_notice(html)
    path.write_text(html, encoding="utf-8")


def main() -> None:
    if OUTPUT_DIR.exists():
        shutil.rmtree(OUTPUT_DIR)
    OUTPUT_DIR.mkdir(parents=True)

    shutil.copytree(BASE_DIR / "app" / "static", OUTPUT_DIR / "static")
    shutil.copytree(BASE_DIR / "uploads", OUTPUT_DIR / "uploads")
    (OUTPUT_DIR / ".nojekyll").write_text("", encoding="utf-8")

    demo_js = """
(function () {
  "use strict";
  document.querySelectorAll("form").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      window.alert("此為靜態展示頁面，登入、放盤及資料修改功能稍後上線。");
    });
  });
})();
"""
    (OUTPUT_DIR / "static" / "js" / "demo.js").write_text(demo_js, encoding="utf-8")

    with TestClient(app) as client:
        response = client.get("/")
        response.raise_for_status()
        write_page(OUTPUT_DIR / "index.html", response.text)

        response = client.get("/cars")
        response.raise_for_status()
        write_page(OUTPUT_DIR / "cars" / "index.html", response.text)

        with SessionLocal() as db:
            car_ids = db.scalars(
                select(Car.id).where(
                    Car.status == "active",
                    Car.title != "test",
                ).order_by(Car.id)
            ).all()

        for car_id in car_ids:
            response = client.get(f"/cars/{car_id}")
            if response.status_code == 200:
                write_page(OUTPUT_DIR / "cars" / f"{car_id}.html", response.text)

    print(f"Static frontend exported to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
