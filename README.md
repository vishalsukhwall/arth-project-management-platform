# 🚀 ARTH Project Management Platform

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688?style=for-the-badge&logo=fastapi&logoColor=white) ![React](https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black) ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white) ![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white) ![Pytest](https://img.shields.io/badge/Pytest-Passed-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)

A full-stack, production-ready Project & Task Management Platform (inspired by Jira & Trello) built for the ARTH Full Stack Engineer assignment. It demonstrates clean layered architecture, centralized **Policy-Based Access Control (PBAC)** (strictly without RBAC), normalized PostgreSQL schema with Alembic migrations, RESTful FastAPI endpoints, a responsive React + Tailwind CSS frontend, automated Pytest coverage, and full Docker Compose orchestration.

---

## 1. Project Overview

The platform enables registered users to create projects, manage project team memberships, create and assign tasks, search/filter/paginate workloads across accessible workspaces, and track live KPI metrics on a personal dashboard.

Rather than static Admin/Manager/Employee roles, **all permissions are evaluated dynamically by a centralized PBAC Policy Engine** based on user identity, resource ownership, project membership, task authorship/assignment, and task lifecycle state.

---

## 2. Tech Stack

| Layer | Technology |
| --- | --- |
| **Backend Framework** | Python 3.10, FastAPI, Uvicorn |
| **ORM & Migrations** | SQLAlchemy 2.0, Alembic |
| **Validation & Settings** | Pydantic v2, pydantic-settings |
| **Authentication & Security** | JWT (`PyJWT`), password hashing (`bcrypt`) |
| **Database** | PostgreSQL 16 (SQLite in-memory for isolated Pytest runs) |
| **Frontend** | React 18, Vite, React Router v6, Axios, Tailwind CSS, Lucide Icons |
| **Testing** | Pytest, FastAPI `TestClient` (`httpx`) |
| **Containerization** | Docker, Docker Compose, Nginx |

---

## 3. Architecture Overview

```text
arth-project-management-platform/
â”œâ”€â”€ backend/
â”‚   â”œâ”€â”€ app/
â”‚   â”‚   â”œâ”€â”€ main.py                     # FastAPI entrypoint, CORS, exception handlers
â”‚   â”‚   â”œâ”€â”€ core/
â”‚   â”‚   â”‚   â”œâ”€â”€ config.py               # Environment-backed Settings
â”‚   â”‚   â”‚   â”œâ”€â”€ security.py             # bcrypt hashing, JWT creation/verification/revocation
â”‚   â”‚   â”‚   â””â”€â”€ exceptions.py           # Standardized JSON error envelope & global handlers
â”‚   â”‚   â”œâ”€â”€ database/
â”‚   â”‚   â”‚   â”œâ”€â”€ base.py                 # SQLAlchemy DeclarativeBase
â”‚   â”‚   â”‚   â””â”€â”€ connection.py           # Engine, SessionLocal, get_db dependency
â”‚   â”‚   â”œâ”€â”€ models/                     # Normalized SQLAlchemy ORM models
â”‚   â”‚   â”œâ”€â”€ schemas/                    # Pydantic request/response schemas + APIResponse[T]
â”‚   â”‚   â”œâ”€â”€ routers/                    # Thin HTTP controllers (auth, projects, tasks, dashboard)
â”‚   â”‚   â”œâ”€â”€ services/                   # Business logic & database orchestration
â”‚   â”‚   â””â”€â”€ authorization/              # Centralized PBAC engine & 7 policy evaluators
â”‚   â”œâ”€â”€ alembic/                        # Migration environment & versioned scripts
â”‚   â”œâ”€â”€ tests/                          # Pytest suite (Auth, Projects, Tasks, PBAC)
â”‚   â”œâ”€â”€ Dockerfile
â”‚   â””â”€â”€ .env.example
â”œâ”€â”€ frontend/
â”‚   â”œâ”€â”€ src/
â”‚   â”‚   â”œâ”€â”€ components/                 # Modals, AlertBanner, StatusBadge, ProtectedRoute
â”‚   â”‚   â”œâ”€â”€ context/                    # AuthContext (JWT lifecycle & 401 auto-logout)
â”‚   â”‚   â”œâ”€â”€ hooks/                      # useAuth hook
â”‚   â”‚   â”œâ”€â”€ layouts/                    # AppLayout (Navbar + responsive Sidebar)
â”‚   â”‚   â”œâ”€â”€ pages/                      # Login, Register, Dashboard, Projects, ProjectDetails, Tasks, TaskDetails
â”‚   â”‚   â”œâ”€â”€ services/                   # Axios client + domain API modules
â”‚   â”‚   â””â”€â”€ utils/                      # Date formatters & error message extractor
â”‚   â”œâ”€â”€ nginx.conf                      # SPA fallback & /api proxy
â”‚   â”œâ”€â”€ Dockerfile
â”‚   â””â”€â”€ .env.example
â”œâ”€â”€ docker-compose.yml
â””â”€â”€ README.md
```

**Design Principles:**
- **Routers** handle HTTP request/response serialization only.
- **Services** enforce business invariants and delegate every access decision to `authorize(...)`.
- **Authorization** is isolated in `app/authorization/` with zero scattered `if user.id == ...` checks in routers.
- **Consistent JSON Envelope:** Every success and error response adheres to `{"success": true/false, "message": "...", "data": ...}`.

---

## 4. Database Schema

The PostgreSQL schema consists of 4 normalized tables managed exclusively through Alembic migrations (`backend/alembic/versions/42e4f2310280_initial_schema.py`):

1. **`users`**: `id` (PK), `name`, `email` (unique, indexed), `password_hash`, `created_at`, `updated_at`
2. **`projects`**: `id` (PK), `name`, `description`, `owner_id` (FK -> `users.id` CASCADE, indexed), `created_at`, `updated_at`
3. **`project_members`**: `id` (PK), `project_id` (FK -> `projects.id` CASCADE, indexed), `user_id` (FK -> `users.id` CASCADE, indexed), `joined_at`
   - `UniqueConstraint('project_id', 'user_id')` prevents duplicate memberships.
   - Creating a project automatically inserts the owner into `project_members`.
4. **`tasks`**: `id` (PK), `project_id` (FK -> `projects.id` CASCADE, indexed), `title`, `description` (nullable; required to complete), `created_by` (FK -> `users.id` CASCADE, indexed), `assignee_id` (FK -> `users.id` SET NULL, indexed), `priority` (`Low` | `Medium` | `High`, indexed), `status` (`Todo` | `In Progress` | `Completed`, indexed), `due_date`, `created_at`, `updated_at`

---

## 5. Centralized PBAC & All 7 Mandatory Policies

All authorization passes through `authorize(user, action, resource, db, context)` in `backend/app/authorization/policy_engine.py`, which dispatches to registered policy evaluators and emits structured audit logs (`PBAC ALLOW` / `PBAC DENY`).

| # | Policy Name | Action Key | Rule & Enforcement |
| --- | --- | --- | --- |
| **1** | **Project Visibility** | `project:view` | Only users with a `ProjectMember` record for the project can view the project, its members, or its tasks (`403 Forbidden` otherwise). |
| **2** | **Project Update** | `project:update` | Only `project.owner_id` can update project details (`403 Forbidden` for non-owner members and outsiders). |
| **3** | **Project Delete** | `project:delete` | Only `project.owner_id` can delete the project, cascade-deleting its memberships and tasks (`403 Forbidden` otherwise). |
| **4** | **Task Creation** | `task:create` | Only members of the target project (`ProjectMember`) can create tasks inside it (`403 Forbidden` for non-members). |
| **5** | **Task Update** | `task:update` | Only the task's creator (`task.created_by == user.id`) **OR** current assignee (`task.assignee_id == user.id`) can edit the task. Other project membersâ€”even the project owner if neither creator nor assigneeâ€”receive `403 Forbidden`. |
| **6** | **Task Delete** | `task:delete` | Allowed **ONLY** when `task.status == "Todo"` **AND** `project.owner_id == user.id`. Deleting `In Progress` or `Completed` tasks, or deletion by a non-owner, returns `403 Forbidden`. |
| **7** | **Task Completion** | `task:complete` | Transitioning to `status == "Completed"` is allowed **ONLY** when `assignee_id` is non-null **AND** `title` and `description` are non-empty. Violations return `422 Unprocessable Entity` with a clear validation message. |

*(Project membership management `project:manage_members` is also centralized in the PBAC engine and restricted to `project.owner_id`. Removing a member automatically sets `assignee_id = NULL` on their tasks in that project.)*

---

## 6. Setup & Running Instructions

### Option A: Docker Compose (Recommended)

Ensure Docker and Docker Compose are installed, then run from the repository root (`arth-project-management-platform/`):

```bash
docker compose up --build
```

Docker Compose starts:
- **`db`** (PostgreSQL 16 with persistent `postgres_data` volume and `pg_isready` healthcheck)
- **`backend`** (runs `alembic upgrade head` automatically on startup, then launches Uvicorn on port `8000`)
- **`frontend`** (builds the Vite React bundle and serves it via Nginx on port `3000`)

Access the application:
- **Frontend UI:** http://localhost:3000
- **Backend API:** http://localhost:8000
- **Interactive Swagger Docs:** http://localhost:8000/docs

To stop and remove containers (preserving DB volume):
```bash
docker compose down
```

### Option B: Local Development Setup

#### 1. Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # Configure DATABASE_URL for your local PostgreSQL instance
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

#### 2. Frontend
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```
Open http://localhost:5173 in your browser.

---

## 7. API Documentation (`/docs`)

Interactive OpenAPI / Swagger documentation is automatically served at **`http://localhost:8000/docs`** (and ReDoc at `/redoc`).

Key endpoints:
- **Auth:** `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`
- **Projects & Members:** `POST /api/projects`, `GET /api/projects`, `GET /api/projects/{id}`, `PUT /api/projects/{id}`, `DELETE /api/projects/{id}`, `POST /api/projects/{id}/members`, `GET /api/projects/{id}/members`, `DELETE /api/projects/{id}/members/{user_id}`
- **Tasks:** `POST /api/projects/{id}/tasks`, `GET /api/projects/{id}/tasks`, `GET /api/tasks`, `GET /api/tasks/{id}`, `PUT /api/tasks/{id}`, `PATCH /api/tasks/{id}`, `DELETE /api/tasks/{id}`
- **Dashboard:** `GET /api/dashboard/stats`

---

## 8. Environment Variables

### Backend (`backend/.env.example`)
| Variable | Description | Default |
| --- | --- | --- |
| `APP_NAME` | Application title | `ARTH Project Management Platform` |
| `APP_ENV` | Environment mode (`development` / `production`) | `development` |
| `LOG_LEVEL` | Logging verbosity | `INFO` |
| `DATABASE_URL` | SQLAlchemy PostgreSQL connection string | `postgresql+psycopg2://postgres:postgres@localhost:5432/arth_pm` |
| `JWT_SECRET_KEY` | HMAC secret key for signing JWTs | *(change in production)* |
| `JWT_ALGORITHM` | JWT signing algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT lifetime in minutes | `60` |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins | `http://localhost:5173,http://localhost:3000,...` |

### Frontend (`frontend/.env.example`)
| Variable | Description | Default |
| --- | --- | --- |
| `VITE_API_BASE_URL` | Backend base URL used by Axios | `http://localhost:8000` |

---

## 9. Testing Instructions

Run the automated Pytest suite from `backend/`:

```bash
cd backend
pytest -v
```

The test suite (`backend/tests/`) verifies:
- `test_auth.py`: Registration, password strength, duplicate email conflict, JWT claims (`sub`, `exp`, `iat`), `/me` auth guard, token revocation on `/logout`.
- `test_projects.py`: Owner auto-membership, membership-scoped project listing, duplicate member rejection, owner removal protection, automatic task unassignment on member removal, cascade deletion.
- `test_tasks.py`: Task creation, non-member assignee validation, search/status/priority filters, pagination, membership-scoped global search, dashboard KPI aggregation.
- `test_pbac.py`: Explicit **Allow and Deny** coverage for all 7 mandatory PBAC policies.

To verify the frontend production bundle:
```bash
cd frontend
npm run build
```

---

## 10. Engineering Assumptions & Trade-offs

1. **In-Memory JWT Revocation List:** `POST /api/auth/logout` revokes tokens via a thread-safe in-memory `jti` store (`app/core/security.py`). This keeps single-instance deployments lightweight without requiring Redis; for multi-replica horizontal scaling, swapping `_revoked_tokens` to Redis is a drop-in change.
2. **Database Check Constraints vs. Native PostgreSQL Enums:** `tasks.status` and `tasks.priority` use `VARCHAR(20)` combined with SQL `CHECK` constraints and Pydantic/Python `Enum` validation rather than native `CREATE TYPE ... AS ENUM`, simplifying Alembic migrations and ensuring identical behavior across PostgreSQL and SQLite test runs.
3. **Effective-State Evaluation on Task Completion:** Policy 7 (`task:complete`) evaluates the *resulting* task state (`proposed_assignee_id`, `proposed_title`, `proposed_description`), allowing users to supply missing details and mark a task `Completed` in a single `PUT`/`PATCH` request while blocking completion whenever required fields remain missing or cleared.
4. **UI Capability Hints vs. Authoritative PBAC:** The React UI hides owner-only controls (e.g., Delete Project, Add/Remove Member) when the logged-in user is not the owner, while keeping the centralized backend PBAC engine as the single source of truth for all security enforcement.

