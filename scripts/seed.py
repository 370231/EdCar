"""建立資料表、管理員帳號與示範車輛。"""

import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import Image, ImageDraw, ImageFont
from sqlalchemy import select

from app.config import settings
from app.database import Base, SessionLocal, engine, init_db
from app.models import Car, CarImage, User
from app.security import hash_password

BRAND_COLORS = {
    "Toyota 豐田": ((196, 30, 58), (40, 40, 48)),
    "Honda 本田": ((200, 16, 46), (30, 30, 36)),
    "Nissan 日產": ((0, 90, 170), (20, 30, 60)),
    "Mazda 萬事得": ((120, 20, 30), (30, 20, 25)),
    "Subaru 富士": ((0, 70, 160), (25, 25, 30)),
    "Suzuki 鈴木": ((0, 110, 180), (20, 40, 60)),
    "Mitsubishi 三菱": ((190, 30, 40), (30, 25, 30)),
    "Lexus 凌志": ((60, 60, 70), (15, 15, 20)),
    "Tesla 特斯拉": ((180, 20, 30), (20, 20, 25)),
    "BYD 比亞迪": ((0, 120, 90), (15, 35, 30)),
    "BMW 寶馬": ((30, 80, 160), (20, 25, 40)),
    "Mercedes-Benz 平治": ((70, 70, 78), (18, 18, 22)),
    "Audi 奧迪": ((160, 20, 30), (25, 20, 25)),
    "Volkswagen 福士": ((20, 70, 150), (20, 25, 40)),
    "Porsche 保時捷": ((150, 20, 30), (25, 20, 25)),
    "Volvo 富豪": ((20, 60, 110), (20, 25, 35)),
    "Land Rover": ((40, 80, 50), (20, 30, 22)),
    "MINI": ((170, 20, 30), (30, 20, 25)),
    "Kia 起亞": ((160, 20, 35), (25, 20, 25)),
    "Hyundai 現代": ((20, 60, 130), (20, 25, 40)),
}

CARS = [
    {
        "title": "Toyota Alphard 2.5 七座豪華版",
        "brand": "Toyota 豐田", "model": "Alphard 2.5", "year": 2019,
        "price": 398000, "mileage": 45000, "engine_cc": 2500,
        "transmission": "自動波", "body_type": "MPV", "district": "旺角",
        "description": "一手車，全程原廠保養，記錄齊全。七座真皮座椅、雙電動側門、天窗、後泊鏡頭。車身無碰撞，內籠保養良好，適合家庭或商務使用。",
    },
    {
        "title": "Honda Stepwgn 1.5 Turbo 六座",
        "brand": "Honda 本田", "model": "Stepwgn 1.5T", "year": 2020,
        "price": 238000, "mileage": 38000, "engine_cc": 1500,
        "transmission": "CVT 無段變速", "body_type": "MPV", "district": "沙田",
        "description": "實用七人車，油耗低。原廠保養，牌費至明年。電動側門、Keyless、後泊鏡頭，家庭代步首選。",
    },
    {
        "title": "Tesla Model 3 Standard Range Plus",
        "brand": "Tesla 特斯拉", "model": "Model 3 SR+", "year": 2021,
        "price": 268000, "mileage": 32000, "engine_cc": 0,
        "transmission": "自動波", "body_type": "電動車", "district": "將軍澳",
        "description": "電池健康度良好，充滿可行約 400 公里。原廠保養，免費超級充電額度已用完。全車玻璃天幕、Autopilot、15 吋中控螢幕。",
    },
    {
        "title": "Mercedes-Benz C200 AMG Line",
        "brand": "Mercedes-Benz 平治", "model": "C200", "year": 2018,
        "price": 248000, "mileage": 56000, "engine_cc": 2000,
        "transmission": "自動波", "body_type": "房車", "district": "中環",
        "description": "AMG 包圍、18 吋合金輪圈、Burmester 音響。原廠保養記錄，剛完成大保養，四條輪胎新換。",
    },
    {
        "title": "BMW 320i Sport 房車",
        "brand": "BMW 寶馬", "model": "320i", "year": 2019,
        "price": 218000, "mileage": 48000, "engine_cc": 2000,
        "transmission": "自動波", "body_type": "房車", "district": "荃灣",
        "description": "Sport 版，M 運動套件，天窗、電動座椅、後泊鏡頭。車主自用，定期保養，車況精神。",
    },
    {
        "title": "Nissan Serena Highway Star",
        "brand": "Nissan 日產", "model": "Serena", "year": 2019,
        "price": 168000, "mileage": 62000, "engine_cc": 2000,
        "transmission": "CVT 無段變速", "body_type": "MPV", "district": "元朗",
        "description": "八座家庭車，雙電動側門、原廠皮座、後泊鏡頭。里數雖高但全程原廠保養，引擎波箱正常。",
    },
    {
        "title": "Volkswagen Golf GTI Performance",
        "brand": "Volkswagen 福士", "model": "Golf GTI", "year": 2018,
        "price": 158000, "mileage": 58000, "engine_cc": 2000,
        "transmission": "雙離合 DCT", "body_type": "揭背車", "district": "灣仔",
        "description": "245 匹馬力，DSG 波箱，運動座椅、數碼儀錶板。車主愛車之人，定期保養，無改裝。",
    },
    {
        "title": "Mazda 3 1.5 High 揭背車",
        "brand": "Mazda 萬事得", "model": "Mazda 3", "year": 2020,
        "price": 148000, "mileage": 35000, "engine_cc": 1500,
        "transmission": "自動波", "body_type": "揭背車", "district": "觀塘",
        "description": "魂動紅車身，内籠新淨，Bose 音響、HUD 抬頭顯示、盲點偵測。一手車，原廠保養。",
    },
    {
        "title": "Subaru Forester 2.0i-S EyeSight",
        "brand": "Subaru 富士", "model": "Forester", "year": 2019,
        "price": 178000, "mileage": 52000, "engine_cc": 2000,
        "transmission": "CVT 無段變速", "body_type": "SUV", "district": "大埔",
        "description": "全時四驅，EyeSight 主動安全系統，天窗、電動尾門。適合假日郊遊，車身無花。",
    },
    {
        "title": "Lexus RX300 Luxury SUV",
        "brand": "Lexus 凌志", "model": "RX300", "year": 2018,
        "price": 328000, "mileage": 61000, "engine_cc": 2000,
        "transmission": "自動波", "body_type": "SUV", "district": "銅鑼灣",
        "description": "豪華 SUV，原廠皮座、電動尾門、全景天窗、Mark Levinson 音響。原廠保養記錄齊全。",
    },
    {
        "title": "Suzuki Swift 1.2 慳油揭背",
        "brand": "Suzuki 鈴木", "model": "Swift", "year": 2019,
        "price": 98000, "mileage": 42000, "engine_cc": 1200,
        "transmission": "CVT 無段變速", "body_type": "揭背車", "district": "深水埗",
        "description": "細車易泊，油耗極低，適合新手或市區代步。原廠保養，牌費至明年初。",
    },
    {
        "title": "Audi A3 1.4 TFSI Sportback",
        "brand": "Audi 奧迪", "model": "A3 1.4T", "year": 2018,
        "price": 138000, "mileage": 55000, "engine_cc": 1400,
        "transmission": "雙離合 DCT", "body_type": "揭背車", "district": "北角",
        "description": "Sportback 五門揭背，S-line 包圍、LED 頭燈、後泊鏡頭。定期保養，車況良好。",
    },
    {
        "title": "Kia Morning 1.2 小車王",
        "brand": "Kia 起亞", "model": "Morning", "year": 2020,
        "price": 78000, "mileage": 28000, "engine_cc": 1200,
        "transmission": "自動波", "body_type": "揭背車", "district": "屯門",
        "description": "低里數，市區代步一流，慳油易泊。原廠保養，車身內籠新淨，無事故。",
    },
    {
        "title": "Hyundai Tucson 2.0 Premium",
        "brand": "Hyundai 現代", "model": "Tucson", "year": 2019,
        "price": 158000, "mileage": 47000, "engine_cc": 2000,
        "transmission": "自動波", "body_type": "SUV", "district": "九龍灣",
        "description": "家庭 SUV，空間寬敞，天窗、電動座椅、後泊鏡頭。一手車，原廠保養記錄。",
    },
    {
        "title": "Toyota Noah 2.0 八座家庭車",
        "brand": "Toyota 豐田", "model": "Noah", "year": 2020,
        "price": 258000, "mileage": 33000, "engine_cc": 2000,
        "transmission": "CVT 無段變速", "body_type": "MPV", "district": "紅磡",
        "description": "八座 MPV，雙電動側門、原廠皮座、後泊鏡頭。里數低，保養良好，適合大家庭。",
    },
]

SELLERS = [
    ("陳先生", "9123 4567", "seller1@edcar.local"),
    ("李小姐", "6234 5678", "seller2@edcar.local"),
    ("黃先生", "6345 6789", "seller3@edcar.local"),
]


def load_font(size: int):
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def make_gradient(width: int, height: int, top: tuple, bottom: tuple) -> Image.Image:
    image = Image.new("RGB", (width, height), top)
    draw = ImageDraw.Draw(image)
    for y in range(height):
        ratio = y / max(1, height - 1)
        color = tuple(int(top[i] + (bottom[i] - top[i]) * ratio) for i in range(3))
        draw.line([(0, y), (width, y)], fill=color)
    return image


def draw_car(image: Image.Image, accent: tuple) -> None:
    draw = ImageDraw.Draw(image, "RGBA")
    w, h = image.size

    # 地面陰影
    draw.ellipse([(w * 0.12, h * 0.78), (w * 0.88, h * 0.86)], fill=(0, 0, 0, 90))

    # 車身
    body = [(w * 0.13, h * 0.68), (w * 0.2, h * 0.5), (w * 0.34, h * 0.44),
            (w * 0.44, h * 0.34), (w * 0.68, h * 0.34), (w * 0.8, h * 0.45),
            (w * 0.89, h * 0.5), (w * 0.9, h * 0.68)]
    draw.polygon(body, fill=(245, 245, 248, 255))
    draw.polygon(body, outline=(220, 220, 228, 255))

    # 車窗
    windows = [(w * 0.47, h * 0.37), (w * 0.66, h * 0.37), (w * 0.75, h * 0.47), (w * 0.47, h * 0.47)]
    draw.polygon(windows, fill=(40, 55, 75, 255))
    rear_window = [(w * 0.36, h * 0.46), (w * 0.44, h * 0.38), (w * 0.44, h * 0.46)]
    draw.polygon(rear_window, fill=(40, 55, 75, 255))

    # 車燈
    draw.rounded_rectangle([(w * 0.86, h * 0.55), (w * 0.91, h * 0.61)], radius=8, fill=(255, 220, 120, 255))
    draw.rounded_rectangle([(w * 0.12, h * 0.55), (w * 0.17, h * 0.61)], radius=8, fill=(255, 80, 80, 255))

    # 車輪
    for cx in (w * 0.31, w * 0.74):
        draw.ellipse([(cx - 62, h * 0.64), (cx + 62, h * 0.88)], fill=(25, 25, 30, 255))
        draw.ellipse([(cx - 30, h * 0.7), (cx + 30, h * 0.82)], fill=(170, 175, 185, 255))
        draw.ellipse([(cx - 12, h * 0.73), (cx + 12, h * 0.79)], fill=(60, 60, 68, 255))

    # 品牌色線條
    draw.rectangle([(0, h * 0.9), (w, h * 0.905)], fill=(*accent, 255))


def make_car_images(car: dict, index: int) -> list[str]:
    colors = BRAND_COLORS.get(car["brand"], ((180, 30, 40), (25, 25, 30)))
    variants = [
        (colors[0], colors[1]),
        (colors[1], colors[0]),
        ((30, 40, 60), (10, 15, 25)),
    ]
    filenames = []
    settings.upload_dir.mkdir(parents=True, exist_ok=True)

    for variant in range(3):
        top, bottom = variants[variant]
        image = make_gradient(1200, 800, top, bottom)
        draw_car(image, colors[0])
        draw = ImageDraw.Draw(image)

        brand_en = car["brand"].split(" ")[0]
        draw.text((60, 52), brand_en.upper(), font=load_font(34), fill=(255, 255, 255))
        draw.text((60, 96), car["model"], font=load_font(52), fill=(255, 255, 255))
        draw.text(
            (60, 170),
            f'{car["year"]}  |  {car["mileage"]:,} km  |  {car["transmission"]}',
            font=load_font(24),
            fill=(235, 235, 240),
        )
        draw.text(
            (60, 730),
            "EDCAR  SHOWCASE IMAGE",
            font=load_font(20),
            fill=(255, 255, 255, 180),
        )

        filename = f"seed_{index}_{variant}.jpg"
        image.save(settings.upload_dir / filename, "JPEG", quality=88, optimize=True)
        filenames.append(filename)

    return filenames


def seed(reset: bool = False) -> None:
    if reset:
        Base.metadata.drop_all(engine)

    init_db()

    with SessionLocal() as db:
        if db.scalar(select(Car).limit(1)) and not reset:
            print("資料庫已有車輛資料，略過。如需重建請執行：python scripts/seed.py --reset")
            return

        admin = db.scalar(select(User).where(User.role == "admin"))
        if admin is None:
            admin = User(
                email=settings.admin_email.lower(),
                name="管理員",
                role="admin",
                password_hash=hash_password(settings.admin_password),
            )
            db.add(admin)

        sellers = []
        for name, phone, email in SELLERS:
            user = db.scalar(select(User).where(User.email == email))
            if user is None:
                user = User(
                    email=email,
                    name=name,
                    phone=phone,
                    role="member",
                    password_hash=hash_password("seller1234"),
                )
                db.add(user)
            sellers.append(user)

        db.flush()

        now = datetime.now()
        statuses = ["active"] * 12 + ["pending", "sold", "rejected"]

        for index, data in enumerate(CARS):
            status = statuses[index]
            owner = sellers[index % len(sellers)]
            car = Car(
                user_id=owner.id,
                status=status,
                reject_reason="圖片模糊，請重新上載清晰車輛照片。" if status == "rejected" else "",
                views=random.randint(15, 900),
                created_at=now - timedelta(days=index * 2 + random.randint(0, 3)),
                **data,
            )
            db.add(car)
            db.flush()

            filenames = make_car_images(data, index)
            for order, filename in enumerate(filenames):
                db.add(CarImage(car_id=car.id, filename=filename, sort_order=order))

        db.commit()
        print("示範資料已建立：")
        print(f"  管理員：{settings.admin_email} / {settings.admin_password}")
        for name, phone, email in SELLERS:
            print(f"  賣家：{email} / seller1234（{name}）")


if __name__ == "__main__":
    seed(reset="--reset" in sys.argv)
