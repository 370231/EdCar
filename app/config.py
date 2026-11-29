from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "EdCar 二手車"
    secret_key: str = "dev-secret-change-me-in-production"
    database_url: str = ""
    upload_dir: Path = BASE_DIR / "uploads"
    max_images: int = 8
    max_image_bytes: int = 5 * 1024 * 1024
    session_max_age: int = 60 * 60 * 24 * 14
    session_https_only: bool = False
    seed_on_startup: bool = False
    page_size: int = 9
    admin_email: str = "admin@edcar.local"
    admin_password: str = "admin1234"

    def model_post_init(self, __context) -> None:
        if not self.database_url:
            self.database_url = f"sqlite:///{BASE_DIR / 'data' / 'cars.db'}"


settings = Settings()
