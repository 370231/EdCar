from tests.conftest import login, make_car


def test_home_and_list_show_active_car(client, seller, db_session):
    car = make_car(db_session, seller)
    response = client.get("/")
    assert response.status_code == 200
    response = client.get("/cars")
    assert response.status_code == 200
    assert "測試 Toyota Alphard" in response.text
    assert str(car.id) in response.text


def test_list_filters_by_brand(client, seller, db_session):
    make_car(db_session, seller, title="豐田測試車", brand="Toyota 豐田")
    make_car(db_session, seller, title="本田測試車", brand="Honda 本田")

    response = client.get("/cars", params={"brand": "Honda 本田"})
    assert response.status_code == 200
    assert "本田測試車" in response.text
    assert "豐田測試車" not in response.text


def test_pending_car_hidden_from_public(client, seller, db_session):
    car = make_car(db_session, seller, status="pending", title="待審核隱藏車")
    response = client.get(f"/cars/{car.id}")
    assert response.status_code == 404

    login(client, seller.email)
    response = client.get(f"/cars/{car.id}")
    assert response.status_code == 200
    assert "待審核" in response.text


def test_register_login_logout(client):
    response = client.post(
        "/register",
        data={
            "email": "new@test.local",
            "name": "新用戶",
            "phone": "9123 4567",
            "password": "password123",
            "password2": "password123",
            "next": "/",
        },
        follow_redirects=False,
    )
    assert response.status_code == 303

    response = client.get("/my")
    assert response.status_code == 200

    client.post("/logout")
    response = client.get("/my", follow_redirects=False)
    assert response.status_code == 303
    assert "/login" in response.headers["location"]


def test_register_rejects_duplicate_email(client, seller):
    response = client.post(
        "/register",
        data={
            "email": seller.email,
            "name": "重複用戶",
            "password": "password123",
            "password2": "password123",
        },
    )
    assert response.status_code == 400
    assert "已被註冊" in response.text


def test_favorite_toggle(client, seller, db_session):
    car = make_car(db_session, seller)
    login(client, seller.email)

    client.post(f"/favorites/{car.id}", data={"next": "/favorites"})
    response = client.get("/favorites")
    assert car.title in response.text

    client.post(f"/favorites/{car.id}", data={"next": "/favorites"})
    response = client.get("/favorites")
    assert car.title not in response.text


def test_cannot_edit_others_listing(client, seller, other_user, db_session):
    car = make_car(db_session, seller)
    login(client, other_user.email)

    response = client.get(f"/my/{car.id}/edit")
    assert response.status_code == 403


def test_sell_requires_login(client):
    response = client.get("/sell", follow_redirects=False)
    assert response.status_code == 303
    assert "/login" in response.headers["location"]


def test_sell_creates_pending_listing(client, seller):
    login(client, seller.email)
    response = client.post(
        "/sell",
        data={
            "title": "新放盤 Honda Stepwgn",
            "brand": "Honda 本田",
            "model": "Stepwgn",
            "year": "2020",
            "price": "238000",
            "mileage": "38000",
            "engine_cc": "1500",
            "transmission": "CVT 無段變速",
            "body_type": "MPV",
            "district": "沙田",
            "description": "實用七人車，原廠保養，牌費至明年。",
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/my"

    response = client.get("/my")
    assert "新放盤 Honda Stepwgn" in response.text
    assert "待審核" in response.text


def test_sell_validation_rejects_bad_price(client, seller):
    login(client, seller.email)
    response = client.post(
        "/sell",
        data={
            "title": "價錢錯誤的車",
            "brand": "Honda 本田",
            "model": "Civic",
            "year": "2020",
            "price": "10",
            "mileage": "1000",
            "engine_cc": "1500",
            "transmission": "自動波",
            "body_type": "房車",
            "district": "沙田",
            "description": "這是一部測試車輛，描述足夠長。",
        },
    )
    assert response.status_code == 400
    assert "價錢" in response.text


def test_admin_can_approve(client, admin_user, seller, db_session):
    car = make_car(db_session, seller, status="pending", title="等待審核的車")
    login(client, admin_user.email)

    response = client.post(f"/admin/{car.id}/approve", follow_redirects=False)
    assert response.status_code == 303

    db_session.refresh(car)
    assert car.status == "active"

    response = client.get(f"/cars/{car.id}")
    assert response.status_code == 200


def test_admin_reject_requires_reason(client, admin_user, seller, db_session):
    car = make_car(db_session, seller, status="pending")
    login(client, admin_user.email)

    response = client.post(f"/admin/{car.id}/reject", data={"reason": ""})
    assert response.status_code == 200
    assert "請填寫拒絕原因" in response.text
    db_session.refresh(car)
    assert car.status == "pending"

    response = client.post(f"/admin/{car.id}/reject", data={"reason": "圖片不清晰"})
    assert response.status_code == 200
    db_session.refresh(car)
    assert car.status == "rejected"
    assert car.reject_reason == "圖片不清晰"


def test_non_admin_cannot_access_admin(client, seller):
    login(client, seller.email)
    response = client.get("/admin")
    assert response.status_code == 403
