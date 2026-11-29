from io import BytesIO
from uuid import uuid4

from fastapi import HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

from .config import settings

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_SIDE = 1600


def save_image(upload: UploadFile) -> str:
    """驗證、壓縮並儲存圖片，回傳檔名。"""
    if upload.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="只接受 JPG、PNG 或 WebP 圖片")

    data = upload.file.read(settings.max_image_bytes + 1)
    if not data:
        raise HTTPException(status_code=400, detail="圖片檔案是空的")
    if len(data) > settings.max_image_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"每張圖片不可超過 {settings.max_image_bytes // (1024 * 1024)}MB",
        )

    try:
        probe = Image.open(BytesIO(data))
        probe.verify()
        image = Image.open(BytesIO(data))
    except (UnidentifiedImageError, OSError):
        raise HTTPException(status_code=400, detail="無法讀取這個圖片檔案")

    if image.mode in ("RGBA", "LA", "P"):
        image = image.convert("RGBA")
        background = Image.new("RGB", image.size, (255, 255, 255))
        background.paste(image, mask=image.split()[-1])
        image = background
    else:
        image = image.convert("RGB")

    image.thumbnail((MAX_SIDE, MAX_SIDE))

    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid4().hex}.jpg"
    image.save(settings.upload_dir / filename, "JPEG", quality=85, optimize=True)
    return filename


def delete_image(filename: str) -> None:
    if not filename:
        return
    try:
        (settings.upload_dir / filename).unlink(missing_ok=True)
    except OSError:
        pass
