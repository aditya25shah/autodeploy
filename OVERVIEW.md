# AutoDeploy — Theoretical & Technical Overview

## 1. Problem Statement

### Theoretical Context
In traditional software delivery, developers manually pull code, install dependencies, run tests, build artifacts, and upload files to servers. This manual cycle causes:
- **Integration Drift:** "Works on my machine" failures caused by inconsistent runtime environments.
- **Human Error:** Skipped tests, misconfigured environment variables, or forgotten deployment steps.
- **Zero Observability:** No single source of truth for which commit is running, why a build failed, or how long pipelines took.

### Core Goal
Eliminate manual release steps by implementing a **Continuous Integration / Continuous Deployment (CI/CD)** platform where every code push is automatically validated, containerized, and gated before reaching production.

---

## 2. The Solution

**AutoDeploy** combines a **GitHub-driven DevOps pipeline** with a **full-stack control plane dashboard**.

### End-to-End Flow
```mermaid
flowchart LR
    Dev["Developer"] -->|git push| GH["GitHub Repo"]
    GH -->|Webhook (HMAC-SHA256)| API["FastAPI Backend"]
    API -->|Persist State| DB["SQLite / PostgreSQL"]
    API -->|Dispatch / Trigger| GHA["GitHub Actions Runner"]

    subgraph Pipeline["6-Stage CI/CD Pipeline"]
        S1["1. Checkout"] --> S2["2. Dependencies"]
        S2 --> S3["3. Tests"]
        S3 --> S4["4. Code Quality"]
        S4 --> S5["5. Docker Build"]
        S5 --> S6["6. Deployment Gate"]
    end

    GHA --> S1
    S6 -->|Signed Callback| API
    S6 -->|Only on CI Pass| Host["Render / Deploy Hook"]
    UI["React Dashboard"] -->|REST + JWT| API
```

### How It Works (Step-by-Step)
1. **Event Detection:** A push to the configured deployment branch triggers GitHub Actions and/or sends a signed webhook (`X-Hub-Signature-256`) to FastAPI.
2. **Backend CI:** Installs Python dependencies, runs `ruff` static analysis, and executes `pytest` tests against an isolated test SQLite database.
3. **Frontend CI:** Installs Node dependencies, runs `vitest` component tests, performs TypeScript checking (`tsc -b`), and generates the optimized Vite bundle.
4. **Containerization:** Builds multi-stage Docker images for backend and frontend, and validates `docker-compose.yml`.
5. **Gated Deployment:** Triggers external deployment (e.g., Render Deploy Hook) **only if all prior CI stages pass**. Any failure blocks deployment immediately.
6. **Observability:** Persists pipeline stages, commit metadata, timestamps, deployment records, and structured logs in the database for inspection in the dashboard.

---

## 3. Core Theoretical Concepts Applied

| Concept | Application in AutoDeploy |
| --- | --- |
| **Continuous Integration (CI)** | Every push/PR automatically verifies linting, typing, and unit/integration tests before merging or shipping. |
| **Continuous Deployment (CD)** | Passing builds automatically trigger downstream deployment hooks without manual intervention. |
| **Fail-Fast & Quality Gates** | A single failed stage marks the pipeline `failed`, sets deployment to `blocked`, and skips remaining stages. |
| **Isolation & Zero-Trust Execution** | Arbitrary repository code is **never** executed inside the FastAPI server; builds run on ephemeral GitHub Actions runners. |
| **Immutable Artifacts** | Multi-stage Docker builds package code + exact dependencies into reproducible container images. |
| **Defense in Depth** | Layered security: bcrypt password hashing, stateless JWT auth, Fernet encryption at rest for tokens/hooks, and HMAC-SHA256 webhook verification. |
| **12-Factor App Config** | All secrets, database URLs, CORS origins, and deploy hooks are injected via environment variables (`.env.example`). |

---

## 4. Technical Architecture & Database Design

### Relational Schema (8 SQLAlchemy Models)
- `users` — Developer accounts with bcrypt-hashed passwords.
- `github_accounts` — Connected GitHub profile metadata + Fernet-encrypted access token (never exposed to the UI).
- `repositories` — Connected `owner/repo` records, deploy branch, workflow filename, webhook state, and last commit snapshot.
- `pipeline_executions` — Individual runs with commit SHA, branch, trigger source, overall status, duration, and GitHub Run ID/URL.
- `pipeline_stages` — Ordered 6-stage breakdown (`checkout`, `dependencies`, `testing`, `quality`, `docker_build`, `deploy`).
- `deployment_records` — Persisted deployment outcomes (`success`, `failed`, `blocked`, `skipped`), provider, URL, and timestamp.
- `pipeline_logs` — Structured log lines indexed by `pipeline_id`, `stage_key`, and `level` (`INFO`, `WARN`, `ERROR`, `SUCCESS`).
- `app_settings` — Per-user deployment provider, encrypted webhook secret, deploy hook, and auto-deploy preferences.

### Security Model
- **Authentication:** `Authorization: Bearer <JWT>` signed with `SECRET_KEY` (HS256) protecting all private API endpoints.
- **Webhook Integrity:** `hmac.compare_digest` validates `sha256=<digest>` against the raw request body using `GITHUB_WEBHOOK_SECRET`.
- **Secret Storage:** Sensitive values (GitHub PAT, deploy hook URL, webhook secret) are encrypted with Fernet (SHA-256 derived key) before database storage.

---

## 5. Libraries Used & Why

### Backend (Python 3.13)
| Library | Purpose & Technical Rationale |
| --- | --- |
| **FastAPI** | High-throughput ASGI framework with Pydantic validation, dependency injection, and automatic OpenAPI docs (`/docs`). |
| **Uvicorn** | Lightweight, production-grade ASGI server. |
| **SQLAlchemy 2.0** | Typed ORM with declarative models and foreign-key cascades; supports SQLite locally and PostgreSQL via connection string swap. |
| **Pydantic v2 / pydantic-settings** | Strict schema validation, serialization, and typed environment config loading. |
| **httpx** | Async HTTP client for non-blocking GitHub REST API calls and deploy hook triggers. |
| **PyJWT** | Stateless, signed JWT session tokens. |
| **bcrypt** | Salted, adaptive password hashing resistant to brute-force attacks. |
| **cryptography (Fernet)** | Authenticated symmetric encryption (AES-128-CBC + HMAC) for secrets at rest. |
| **pytest / pytest-asyncio** | Automated integration and unit testing using FastAPI's `TestClient`. |
| **ruff** | Rust-based Python linter enforcing code quality in milliseconds during CI. |

### Frontend (React + TypeScript)
| Library | Purpose & Technical Rationale |
| --- | --- |
| **React 18** | Declarative component architecture for dashboards, modals, and live status views. |
| **TypeScript** | Static typing synchronized with backend DTO schemas to eliminate runtime contract bugs. |
| **Vite 6** | ESM-based dev server with instant HMR, `/api` dev proxy, and Rollup production bundling. |
| **Tailwind CSS v4** | Zero-runtime-overhead utility styling for a consistent minimalist dark UI system. |
| **React Router v7** | Client-side routing supporting configurable `basename` for both Docker (`/`) and GitHub Pages (`/autodeploy/`). |
| **Lucide React** | Tree-shakeable, uniform SVG icons for pipeline stages and navigation. |
| **Vitest + Testing Library** | Fast JSDOM-based unit/component testing for UI reliability. |

---

## 6. Technologies Used & Why

| Technology | Why We Used It |
| --- | --- |
| **GitHub Actions** | Managed, ephemeral CI runners triggered automatically on push/PR — zero self-hosted runner maintenance. |
| **GitHub Webhooks** | Event-driven push notifications replace inefficient polling. |
| **GitHub Pages** | Free, automated static hosting directly from GitHub Actions for the frontend UI (`pages.yml`). |
| **Docker (Multi-Stage Builds)** | Separates build toolchains from runtime images (non-root Python 3.13 slim + Nginx Alpine) for smaller, safer containers. |
| **Docker Compose** | Declarative local orchestration uniting backend, frontend, Nginx proxy, volumes, and health checks. |
| **Nginx** | High-concurrency reverse proxy routing `/api/` to FastAPI, serving SPA static assets, and injecting security headers. |
| **SQLite / PostgreSQL** | Zero-config SQLite for local dev/testing; seamless migration to PostgreSQL in production. |
| **Render Blueprint** | Infrastructure-as-code spec (`deploy/render.yaml`) for one-click cloud hosting of the full stack. |

---

## 7. MVP (Minimum Viable Product)

Delivered and verified in this repository:
- Full JWT auth system (register, login, protected `/api/*` routes).
- GitHub integration (encrypted PAT, repo/branch/commit lookup, webhook registration, Actions dispatch).
- Verified GitHub webhook receiver (`push`, `workflow_run`, `ping`) with branch filtering.
- Active GitHub Actions CI/CD workflows:
  - [`autodeploy-ci.yml`](.github/workflows/autodeploy-ci.yml) — backend lint/test, frontend test/build, Docker image builds, gated deploy hook.
  - [`pages.yml`](.github/workflows/pages.yml) — automated frontend deployment to GitHub Pages.
- 6-stage pipeline execution tracking, retry, CI-gated deployment, and persisted deployment history.
- Terminal-style filterable log viewer (by pipeline ID, stage, severity level, and keyword).
- Real-time database-backed dashboard analytics (totals, pass rate, 7-day trend, recent activity).
- Automated verification: **10/10 backend tests**, **ruff clean**, **3/3 frontend tests**, and **clean production builds**.

---

## 8. Best Point of AutoDeploy

**Strict, Honest, Security-First CI/CD Gating.**

1. **Never executes untrusted code on the API server** — delegates builds/tests to isolated GitHub Actions runners.
2. **Real failure blocking** — any failed test or quality check mathematically blocks deployment (`status = blocked`).
3. **No fake success** — when external deploy credentials aren't configured, AutoDeploy explicitly reports `skipped` with actionable setup guidance instead of simulating a deployment.
4. **Dual deployment modes** — runs purely on **GitHub Actions + GitHub Pages** for free, or scales to the **full Docker / Render stack** with a single Blueprint.
