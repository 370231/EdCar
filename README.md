# EdCar 二手車

香港二手車買賣示範網站，包含完整前端與後端：車輛搜尋、詳情頁、會員註冊登入、收藏、放盤上載圖片，以及管理員審核後台。

## 技術棧

| 層 | 技術 |
|---|---|
| 後端 | Python 3.12 + FastAPI + Uvicorn |
| 模板 | Jinja2（伺服器端渲染，自動轉義防 XSS） |
| 資料庫 | SQLite + SQLAlchemy 2.0 |
| 前端 | HTML + CSS + 原生 JavaScript（無 build step） |
| 登入 | Session Cookie（Starlette SessionMiddleware）+ bcrypt 密碼雜湊 |
| 圖片 | Pillow 驗證、壓縮，存於本機 `uploads/` |
| 測試 | pytest + FastAPI TestClient |

## 快速開始

```bash
cd EdCar

# 第一次：建立虛擬環境並安裝依賴
/opt/homebrew/bin/python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt

# 建立資料庫與 15 筆示範車輛
.venv/bin/python scripts/seed.py

# 啟動（http://127.0.0.1:8000）
.venv/bin/uvicorn app.main:app --reload --port 8000
```

或者直接執行：

```bash
./run.sh
```

## 示範帳號

| 角色 | 電郵 | 密碼 |
|---|---|---|
| 管理員 | `admin@edcar.local` | `admin1234` |
| 賣家一 | `seller1@edcar.local` | `seller1234` |
| 賣家二 | `seller2@edcar.local` | `seller1234` |
| 賣家三 | `seller3@edcar.local` | `seller1234` |

管理員登入後可到 `/admin` 審核刊登。示範資料中已預留「待審核」、「已售」、「已拒絕」各一筆，方便測試。

## 功能

- **首頁**：最新放盤、熱門品牌、平台統計。
- **搵車**：關鍵字、品牌、地區、車身類型、波箱、價錢區間、年份下限、排序、分頁。
- **詳情頁**：圖片畫廊、規格表、車輛描述、賣家資料、WhatsApp 直接聯絡、收藏。
- **會員**：註冊、登入、登出；密碼 bcrypt 雜湊；Session Cookie。
- **收藏**：加入／移除收藏，收藏清單。
- **放盤**：填寫資料、上載最多 8 張圖片（每張 5MB，自動壓縮至 1600px）。
- **我的刊登**：編輯、刪除、標記已售；修改後重新進入待審核。
- **管理後台**：待審核／售賣中／已售／已拒絕／已下架分類；通過、拒絕（需填原因）、下架、刪除。
- **權限**：只有車主或管理員可編輯／刪除該刊登；只有管理員可進入後台。

## 專案結構

```
EdCar/
├── app/
│   ├── main.py            # FastAPI 入口、middleware、例外處理
│   ├── config.py          # 環境設定（.env）
│   ├── database.py        # SQLite 連線與 session
│   ├── models.py          # users / cars / car_images / favorites
│   ├── constants.py       # 品牌、地區、波箱等選項
│   ├── security.py        # 密碼雜湊、登入與權限依賴
│   ├── images.py          # 圖片驗證與壓縮
│   ├── templating.py      # Jinja2 設定、flash 訊息
│   ├── utils.py           # 安全轉址、數字解析
│   ├── routers/
│   │   ├── pages.py       # 首頁、列表、詳情
│   │   ├── auth.py        # 註冊、登入、登出
│   │   ├── cars.py        # 放盤、編輯、我的刊登
│   │   ├── favorites.py   # 收藏
│   │   └── admin.py       # 審核後台
│   ├── templates/
│   └── static/
├── scripts/seed.py        # 示範資料 + 自動產生車輛圖片
├── tests/
├── uploads/               # 上載圖片
├── data/cars.db           # SQLite 資料庫
├── requirements.txt
└── run.sh
```

## 路由

| 方法 | 路徑 | 說明 |
|---|---|---|
| GET | `/` | 首頁 |
| GET | `/cars` | 車輛列表與篩選 |
| GET | `/cars/{id}` | 車輛詳情 |
| GET/POST | `/register` | 註冊 |
| GET/POST | `/login` | 登入 |
| POST | `/logout` | 登出 |
| GET/POST | `/sell` | 放盤 |
| GET | `/my` | 我的刊登 |
| GET/POST | `/my/{id}/edit` | 編輯刊登 |
| POST | `/my/{id}/sold` | 標記已售 |
| POST | `/my/{id}/delete` | 刪除刊登 |
| GET | `/favorites` | 收藏清單 |
| POST | `/favorites/{id}` | 加入／移除收藏 |
| GET | `/admin` | 管理後台（`?status=pending` 等） |
| POST | `/admin/{id}/approve` | 通過審核 |
| POST | `/admin/{id}/reject` | 拒絕（需填原因） |
| POST | `/admin/{id}/unlist` | 下架 |
| POST | `/admin/{id}/delete` | 永久刪除 |

## 設定

複製 `.env.example` 為 `.env` 後修改：

```bash
cp .env.example .env
```

- `SECRET_KEY`：Session 簽章金鑰，正式環境必須改成隨機字串。
- `ADMIN_EMAIL` / `ADMIN_PASSWORD`：首次啟動時自動建立的管理員帳號。
- `DATABASE_URL`、`UPLOAD_DIR`：可選，預設使用專案內的 `data/cars.db` 與 `uploads/`。

## 測試

```bash
.venv/bin/python -m pytest -q
```

涵蓋：首頁／列表、品牌篩選、待審核隱藏、註冊登入登出、重複電郵、收藏切換、越權編輯、放盤驗證、管理員審核與拒絕、非管理員權限。

## 部署注意

1. 設定高強度 `SECRET_KEY`，並把 `https_only=True` 加回 SessionMiddleware。
2. 用反向代理（Nginx / Caddy）處理 HTTPS 與靜態檔案。
3. `uploads/` 與 `data/` 需要持久化磁碟；多機部署請改用 S3／R2 與 PostgreSQL。
4. SQLite 適合單機中小流量；高併發寫入請換 PostgreSQL（改 `DATABASE_URL` 並安裝 driver）。
5. 建議加上 CSRF token、登入失敗次數限制與電郵驗證（目前 SameSite=Lax 已阻擋大部分跨站 POST）。

## 已知限制

- 示範圖片由 Pillow 自動生成，不是真實車輛照片。
- 未包含站內訊息、金流、電郵驗證、密碼重設。
- 車輛資料與賣家電話均為虛構，只供示範。
