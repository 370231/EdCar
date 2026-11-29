import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Car, User  # noqa: E402
from app.security import hash_password  # noqa: E402


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)


@pytest.fixture()
def client(db_session):
    def override():
        yield db_session

    app.dependency_overrides[get_db] = override
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def seller(db_session):
    user = User(
        email="seller@test.local",
        name="測試賣家",
        phone="9123 4567",
        password_hash=hash_password("password123"),
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture()
def other_user(db_session):
    user = User(
        email="other@test.local",
        name="另一位賣家",
        password_hash=hash_password("password123"),
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture()
def admin_user(db_session):
    user = User(
        email="admin@test.local",
        name="測試管理員",
        role="admin",
        password_hash=hash_password("password123"),
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def make_car(db_session, user, **overrides):
    data = {
        "user_id": user.id,
        "title": "測試 Toyota Alphard 七座",
        "brand": "Toyota 豐田",
        "model": "Alphard 2.5",
        "year": 2019,
        "price": 398000,
        "mileage": 45000,
        "engine_cc": 2500,
        "transmission": "自動波",
        "body_type": "MPV",
        "district": "旺角",
        "description": "車況良好，原廠保養記錄齊全，適合家庭使用。",
        "status": "active",
    }
    data.update(overrides)
    car = Car(**data)
    db_session.add(car)
    db_session.commit()
    db_session.refresh(car)
    return car


def login(client, email, password="password123"):
    return client.post(
        "/login",
        data={"email": email, "password": password},
        follow_redirects=False,
    )
