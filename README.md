# AutoDeploy

**Ship Code. Automatically.**

AutoDeploy is a production-oriented automated CI/CD pipeline and web deployment platform built with **React**, **TypeScript**, **FastAPI**, **SQLAlchemy**, **GitHub Actions**, **Docker**, and **Nginx**.

Connect your GitHub repositories, verify push webhooks with HMAC-SHA256 signatures, execute automated tests and code quality checks on GitHub Actions runners, build multi-stage Docker images, and trigger automated deployments only after every CI stage succeeds.

---

## Key Features

- **Minimalist Dark DevOps Dashboard** — Landing page, metrics dashboard, repository management, 6-stage pipeline tracker, deployment history, terminal-like log viewer, and settings.
- **Real GitHub Integration** — Connect via GitHub Personal Access Token (encrypted at rest with Fernet; never exposed to the frontend). Fetch repositories, branches, and commits. Register push & `workflow_run` webhooks.
- **HMAC-SHA256 Webhook Security** — Verifies `X-Hub-Signature-256` on every incoming GitHub webhook and `X-AutoDeploy-Signature` on GitHub Actions callbacks.
- **Strict CI Gate Enforcement** — Failed tests, lint checks, or builds automatically block downstream deployment. Arbitrary repository code is never executed inside the FastAPI backend.
- **Multi-Stage Docker & Compose** — Containerized backend (non-root Python 3.13), frontend (Nginx static build), and reverse-proxy Nginx with health checks.
- **Modular Database Layer** — Uses SQLite for zero-config local development and switches cleanly to PostgreSQL via `DATABASE_URL`.
- **Honest Deployment Integration** — Triggers Render deploy hooks or custom deployment webhooks after CI succeeds. When external credentials aren't configured, deployments are marked `skipped` with actionable setup guidance instead of faking success.

---

## Architecture

```mermaid
flowchart LR
    Dev["Developer"] -->|git push| GH["GitHub Repository"]
    GH -->|Signed Push Webhook<br/>HMAC-SHA256| API["FastAPI Backend"]
    API -->|Verify Signature &<br/>Persist Pipeline| DB["SQLite / PostgreSQL"]
    API -->|Dispatch Workflow| GHA["GitHub Actions Runner"]

    subgraph CI["CI/CD Pipeline"]
        S1["1. Source Checkout"] --> S2["2. Install Dependencies"]
        S2 --> S3["3. Automated Testing"]
        S3 --> S4["4. Code Quality Checks"]
        S4 --> S5["5. Docker Build"]
        S5 --> S6["6. Deployment Gate"]
    end

    GHA --> S1
    S6 -->|Signed Callback| API
    S6 -->|Only on CI Success| Host["Render / Deploy Hook"]
    UI["React + TypeScript Dashboard"] -->|REST API + JWT| API
    Nginx["Nginx Reverse Proxy"] --> UI
    Nginx --> API
```

---

## Technology Stack

| Layer | Technologies |
| --- | --- |
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS v4, React Router, Lucide React |
| **Backend** | Python 3.13, FastAPI, SQLAlchemy 2.0, Pydantic v2, httpx, PyJWT, bcrypt, Cryptography (Fernet) |
| **Database** | SQLite (local development) / PostgreSQL (production via `DATABASE_URL`) |
| **DevOps** | GitHub Actions, Docker, Docker Compose, Nginx, Render Blueprint |
| **Testing** | Pytest, FastAPI TestClient, Ruff, Vitest, React Testing Library |

---

## Project Structure

```text
devops/
├── .github/workflows/
│   └── autodeploy-ci.yml         # Full CI/CD workflow (test, lint, build, docker, deploy)
├── backend/
│   ├── app/
│   │   ├── api/                  # REST routers (auth, github, repositories, webhooks, pipelines, deployments, logs, analytics, settings)
│   │   ├── core/                 # Config, database, JWT/Fernet/HMAC security, auth deps
│   │   ├── models/               # SQLAlchemy models (8 tables)
│   │   ├── schemas/              # Pydantic v2 request/response schemas
│   │   ├── services/             # GitHub API client, pipeline lifecycle, deployment hooks
│   │   └── main.py               # FastAPI entry point
│   ├── tests/                    # Pytest suite
│   ├── Dockerfile                # Multi-stage non-root backend image
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/           # Layout, StatusBadge, StatCard, Modal, EmptyState, ProtectedRoute
│   │   ├── context/              # AuthContext (JWT session management)
│   │   ├── lib/                  # API client & formatters
│   │   ├── pages/                # Landing, Login, Dashboard, Repositories, Pipelines, PipelineDetail, Deployments, Logs, Settings
│   │   ├── types/                # TypeScript interfaces
│   │   ├── __tests__/            # Vitest component tests
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── Dockerfile                # Multi-stage build + Nginx
│   ├── nginx.conf
│   ├── package.json
│   └── vite.config.ts
├── deploy/
│   └── render.yaml               # Render Blueprint deployment spec
├── nginx/
│   └── nginx.conf                # Reverse proxy for Docker Compose
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Quick Start (Local Development)

### 1. Environment Variables

```bash
cp .env.example .env
```

Edit `.env` and set at minimum `SECRET_KEY` and `GITHUB_WEBHOOK_SECRET`.

### 2. Backend (FastAPI)

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

- API base URL: `http://localhost:8000/api`
- Interactive Swagger docs: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

### 3. Frontend (React + Vite)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` requests directly to `http://127.0.0.1:8000`.

---

## Running with Docker Compose

```bash
cp .env.example .env
docker compose up --build
```

Services started:
- **nginx**: `http://localhost:80` (reverse proxy)
- **frontend**: served by Nginx behind `/ `
- **backend**: FastAPI API behind `/api/` with `/health` health check and persistent `autodeploy_data` volume

---

## Environment Variable Reference

| Variable | Required | Description |
| --- | --- | --- |
| `SECRET_KEY` | Yes (prod) | Signing key for JWT access tokens (also derives Fernet key if `ENCRYPTION_KEY` is blank). |
| `ENCRYPTION_KEY` | Optional | Dedicated passphrase for encrypting stored GitHub tokens & deploy hooks. |
| `DATABASE_URL` | No | Defaults to `sqlite:///./autodeploy.db`. Set `postgresql://...` for PostgreSQL. |
| `CORS_ORIGINS` | No | Comma-separated allowed frontend origins. |
| `GITHUB_WEBHOOK_SECRET` | Yes | Shared secret used to verify HMAC-SHA256 webhook and callback signatures. |
| `PUBLIC_BASE_URL` | Yes (webhooks) | Publicly reachable URL of your backend (e.g. Render URL or ngrok URL). |
| `RENDER_DEPLOY_HOOK_URL` | Optional | Render deploy hook URL for automated deployments after CI passes. |
| `DEPLOY_WEBHOOK_URL` | Optional | Generic deployment webhook URL (Railway, Fly, custom Docker host). |
| `DEPLOY_WEBHOOK_TOKEN` | Optional | Bearer token sent with generic deployment webhooks. |
| `VITE_API_BASE_URL` | No | Frontend API base URL (defaults to `/api`). |

---

## GitHub Integration & Webhook Setup

1. Sign in to AutoDeploy and open **Settings**.
2. Create a GitHub Personal Access Token with scopes:
   - `repo`
   - `admin:repo_hook`
   - `workflow`
3. Paste the token in **Settings → GitHub Integration**. AutoDeploy verifies it against `GET /user` and stores it encrypted with Fernet.
4. Set your **GitHub Webhook Secret** in Settings or via `GITHUB_WEBHOOK_SECRET`.
5. Go to **Repositories → Connect Repository**, pick a repo and deployment branch.
6. Register the webhook automatically (requires a public `PUBLIC_BASE_URL`) or configure it manually in GitHub under **Settings → Webhooks**:
   - **Payload URL**: `<PUBLIC_BASE_URL>/api/webhooks/github`
   - **Content type**: `application/json`
   - **Secret**: same as `GITHUB_WEBHOOK_SECRET`
   - **Events**: `push`, `workflow_run`

---

## GitHub Actions Secrets

To enable full automated cloud deployment from `.github/workflows/autodeploy-ci.yml`, add these secrets in your GitHub repository (**Settings → Secrets and variables → Actions**):

- `RENDER_DEPLOY_HOOK_URL` *(or `DEPLOY_WEBHOOK_URL` + `DEPLOY_WEBHOOK_TOKEN`)*
- `AUTODEPLOY_CALLBACK_URL` — e.g. `https://your-backend.onrender.com/api/pipelines/callback`
- `GITHUB_WEBHOOK_SECRET` — matching your backend secret

---

## Deploying to Render

This repository includes [`deploy/render.yaml`](deploy/render.yaml):

1. Push the repository to GitHub.
2. In Render, choose **New → Blueprint** and select the repo.
3. Fill in the prompted env vars (`GITHUB_WEBHOOK_SECRET`, `RENDER_DEPLOY_HOOK_URL`, `PUBLIC_BASE_URL`, `CORS_ORIGINS`, `VITE_API_BASE_URL`).
4. Render provisions the PostgreSQL database, Dockerized FastAPI backend, and static React frontend.

---

## API Overview

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/health` | Service health check |
| `POST` | `/api/auth/register` | Create user account & return JWT |
| `POST` | `/api/auth/login` | Authenticate user & return JWT |
| `GET` | `/api/auth/me` | Current authenticated user |
| `GET` | `/api/github/account` | Connected GitHub account metadata (no token) |
| `POST` | `/api/github/connect` | Validate & encrypt GitHub token |
| `GET` | `/api/github/repos` | List accessible GitHub repositories |
| `GET` | `/api/github/repos/{owner}/{repo}/branches` | List repository branches |
| `GET` | `/api/github/repos/{owner}/{repo}/commits` | List recent commits |
| `GET/POST` | `/api/repositories` | List or connect repositories |
| `PATCH/DELETE` | `/api/repositories/{id}` | Update config or disconnect repository |
| `POST` | `/api/repositories/{id}/webhook` | Register GitHub push webhook |
| `POST` | `/api/repositories/{id}/trigger` | Manually trigger a pipeline execution |
| `POST` | `/api/webhooks/github` | Verified GitHub `push` & `workflow_run` receiver |
| `GET` | `/api/pipelines` | List pipeline executions (filterable) |
| `GET` | `/api/pipelines/{id}` | Pipeline details with 6 stages |
| `GET` | `/api/pipelines/{id}/logs` | Logs for a specific pipeline |
| `POST` | `/api/pipelines/{id}/retry` | Retry a pipeline execution |
| `POST` | `/api/pipelines/callback` | HMAC-signed GitHub Actions stage callback |
| `GET` | `/api/deployments` | List persisted deployment records |
| `POST` | `/api/deployments/from-pipeline/{id}` | Trigger CI-gated deployment |
| `GET` | `/api/logs` | Query & filter all pipeline logs |
| `GET` | `/api/analytics/dashboard` | Live dashboard statistics & 7-day trend |
| `GET/PATCH` | `/api/settings` | Integration & deployment settings |

---

## Running Tests

### Backend

```bash
cd backend
pytest
ruff check app tests
```

### Frontend

```bash
cd frontend
npm run test -- --run
npm run build
```

---

## Troubleshooting

- **Webhook returns `401 Invalid webhook signature`**: Ensure the secret in GitHub Webhooks matches `GITHUB_WEBHOOK_SECRET` (or the secret saved in Settings).
- **Webhook returns `503 Webhook secret is not configured`**: Set `GITHUB_WEBHOOK_SECRET` in `.env` or save one in **Settings**.
- **Deployment status is `skipped`**: CI succeeded, but neither `RENDER_DEPLOY_HOOK_URL` nor `DEPLOY_WEBHOOK_URL` is configured. Add a deploy hook in `.env` or Settings to enable real deployments.
- **GitHub API rate limit / 401**: Verify your token hasn't expired and includes `repo`, `admin:repo_hook`, and `workflow` scopes.
