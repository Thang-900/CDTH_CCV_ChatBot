# CDTH_CCV_ChatBot

Game trinh thám thẩm vấn: Unity client giao tiếp với backend FastAPI; backend quản lý phiên vụ án, trạng thái tâm lý nghi phạm và hội thoại AI.

## 1. Tổng quan & kiến trúc hệ thống

Backend dùng **Python 3.10 (CI)**, FastAPI, Pydantic, SQLAlchemy/Alembic, PostgreSQL, JWT (PyJWT) và Groq LLM. Bộ máy OCC cập nhật năm trục tâm lý (trust, stress, fear, confidence, defensiveness); các lời gọi Groq phân loại tác động hội thoại, tạo lời thoại và phân tích lời nói dối.

```mermaid
flowchart LR
    C[Unity Client / API Client] -->|HTTP + Bearer JWT| R[FastAPI Router]
    R -->|Auth, permission, ownership| D[Dependencies]
    D --> S[Interrogation Service]
    S --> A[Groq: appraisal / dialogue / lie analysis]
    S --> O[OCC Emotion Engine]
    S --> Repo[Repositories]
    Repo --> DB[(PostgreSQL)]
    S --> R
    R --> C
```

Router xác thực token và quyền trước khi xử lý. Service phối hợp nghiệp vụ, AI, OCC và repository để lưu/đọc phiên chơi, hội thoại, manh mối và vật chứng. Thiếu `GROQ_API_KEY` hoặc Groq không khả dụng sẽ làm các thao tác cần LLM trả lỗi 503.

> **Tích hợp Unity:** API client trong `CDTH_CCV_ChatBot/Assets/MyAsset/scripts/InterrogationApiClient.cs` hiện gọi `/interrogations/...`; backend đang công bố các route `/api/v1/sessions/...` và `/api/v1/interrogation/...`. Cần đồng bộ client với API hiện tại để chạy tích hợp end-to-end.

## 2. Cấu trúc thư mục

```text
.
├── .github/workflows/backend.yml   # CI, build image và publish theo version tag
├── CDTH_CCV_ChatBot/               # Unity client
└── backend-server/
    ├── main.py                     # FastAPI app, healthcheck, middleware, error handlers
    ├── requirements*.txt           # Runtime và test dependencies
    ├── Dockerfile                  # Image API
    ├── docker-compose.yml          # Backend + PostgreSQL cho local
    ├── ai/                         # Groq client, appraisal, dialogue, lie analysis
    ├── alembic/                    # Migration schema; versions chứa migration
    ├── database/                   # SQLAlchemy Base, engine, session dependency
    ├── models/                     # ORM: user/RBAC, case/NPC, session, conversation...
    ├── repositories/               # Truy vấn và ghi session, conversation, clue/evidence
    ├── routers/                    # HTTP endpoints, auth/permission và owner checks
    ├── schemas/                     # Pydantic request/response và error schemas
    ├── security/                    # Hash mật khẩu và tạo/đọc JWT
    ├── services/                    # Nghiệp vụ thẩm vấn, mapper và OCC engine
    ├── scripts/                     # Seed vụ án mẫu và gán role cho user
    ├── tests/                       # API auth/RBAC và unit test OCC
    ├── npcs_data.py                 # Dữ liệu cấu hình vụ án/NPC độc lập
    └── alembic.ini                  # Cấu hình Alembic
```

Migration hiện có tạo các bảng game cốt lõi, rồi tạo role/permission mặc định. `scripts/seed_sample_case.py` là seed riêng cho một vụ án mẫu; nội dung `npcs_data.py` không được import bởi service hiện tại. CORS đang cho phép mọi origin trong `main.py`; cần giới hạn khi triển khai thật.

## 3. Cài đặt & chạy local

Các lệnh dưới đây dùng PowerShell và chạy từ thư mục repository:

```powershell
cd backend-server
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Tạo `backend-server/.env` (không commit file này). PostgreSQL mặc định dưới đây khớp cấu hình phát triển trong Compose:

```dotenv
DATABASE_URL=postgresql+psycopg2://detective_user:detective_password@localhost:5432/detective_db
JWT_SECRET_KEY=<secret-ngau-nhien-it-nhat-32-bytes>
GROQ_API_KEY=<groq-api-key>
```

Sinh secret bằng `python -c "import secrets; print(secrets.token_urlsafe(32))"` rồi chép kết quả vào `JWT_SECRET_KEY`. Ứng dụng kiểm tra secret có ít nhất **32 bytes UTF-8**; không dùng chuỗi mẫu ở CI cho môi trường thật. `JWT_ACCESS_TOKEN_MINUTES` là tùy chọn (mặc định 60 phút). Các tùy chọn Groq là `GROQ_EVALUATOR_MODEL`, `GROQ_DIALOGUE_MODEL` và `GROQ_TIMEOUT` (mặc định lần lượt `llama-3.1-8b-instant`, `llama-3.3-70b-versatile`, `20.0` giây).

Khởi động PostgreSQL, migrate, rồi chạy API:

```powershell
docker compose up -d db
python -m alembic upgrade head
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Compose không tự chạy migration. API healthcheck ở `http://localhost:8000/health`; tài liệu tương tác FastAPI ở `http://localhost:8000/docs`. Có thể nạp dữ liệu mẫu bằng `python -m scripts.seed_sample_case`.

## 4. Xác thực & phân quyền (Auth & RBAC)

- `POST /api/v1/auth/register` tạo tài khoản với role `player`; `POST /api/v1/auth/login` xác thực mật khẩu đã hash và cấp JWT HS256. Token mặc định hết hạn sau 60 phút.
- Gửi token ở header `Authorization: Bearer <access_token>`. Backend đọc user từ claim `sub`, sau đó kiểm tra permission và quyền sở hữu session; người dùng chỉ đọc/thao tác session của chính mình.
- Migration tạo sẵn hai role: `player` có quyền `sessions:create`, `sessions:read`, `sessions:chat`, `sessions:evidence`, `sessions:accuse`; `admin` có các quyền trên và `rbac:manage`.
- Không có đăng ký admin công khai. Tạo tài khoản qua API trước, rồi từ `backend-server` gán một role đã định nghĩa:

  ```powershell
  python -m scripts.set_user_role <username> admin
  # hoặc
  python -m scripts.set_user_role <username> player
  ```

  Script thay thế danh sách role hiện tại bằng role được chọn; nó không tạo user/role. `GET /api/v1/admin/roles` yêu cầu quyền `rbac:manage`.

## 5. API endpoints chính

Tất cả route trừ `/health` và hai route auth đều cần Bearer JWT và permission tương ứng.

| Method | Đường dẫn | Auth | Chức năng |
|---|---|---|---|
| `GET` | `/health` | Không | Healthcheck, trả trạng thái API |
| `POST` | `/api/v1/auth/register` | Không | Tạo tài khoản `player`, trả access token |
| `POST` | `/api/v1/auth/login` | Không | Đăng nhập và cấp access token |
| `GET` | `/api/v1/admin/roles` | `admin` (`rbac:manage`) | Xem role và permission |
| `POST` | `/api/v1/sessions` | `sessions:create` | Tạo phiên chơi vụ án |
| `GET` | `/api/v1/sessions/{session_id}` | `sessions:read` | Khôi phục trạng thái phiên |
| `GET` | `/api/v1/sessions/{session_id}/npcs/{npc_id}/history` | `sessions:read` | Xem lịch sử hội thoại/tâm lý NPC |
| `POST` | `/api/v1/sessions/{session_id}/accuse` | `sessions:accuse` | Buộc tội NPC và kết thúc phiên |
| `POST` | `/api/v1/interrogation/chat` | `sessions:chat` | Gửi lượt thẩm vấn, tùy chọn dùng manh mối/kỹ năng |
| `POST` | `/api/v1/interrogation/evidence` | `sessions:evidence` | Xuất trình vật chứng đã thu thập |

Schema request/response đầy đủ có trong `/docs` và các file `backend-server/schemas/`.

## 6. Testing & CI/CD

Chạy test từ `backend-server`:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Test cấu hình SQLite in-memory; CI chạy workflow `.github/workflows/backend.yml` trên push vào `main`, pull request vào `main` và tag `v*`:

1. **test:** Python 3.10 + PostgreSQL 16, cài dependencies, chạy Alembic migration rồi `pytest`.
2. **build:** chỉ chạy sau test thành công, build Docker image nhưng không publish.
3. **publish:** chỉ với tag `v*`, sau test/build; push image lên GitHub Container Registry (GHCR).
