# AutoDeploy — Project Overview

## 1. Problem Statement

Deploying web applications manually is slow, repetitive, and error-prone. Developers often push code without running automated tests, forget environment steps, ship broken builds to production, and have no centralized place to inspect pipeline status, logs, or deployment history.

---

## 2. The Solution

**AutoDeploy** is an automated CI/CD pipeline and web deployment platform that connects directly to GitHub.

When a developer pushes code to a branch:
1. GitHub triggers a signed push webhook (HMAC-SHA256 verified) or runs the **GitHub Actions** workflow directly.
2. **Backend CI** installs dependencies, runs `ruff` linting, and executes `pytest` automated tests.
3. **Frontend CI** installs dependencies, runs `vitest` tests, checks TypeScript, and builds the production bundle.
4. **Docker Build** creates multi-stage, production-ready images for both backend and frontend and validates `docker-compose.yml`.
5. **Deployment Gate** triggers automated deployment (e.g., Render Deploy Hook) **only if every CI stage succeeds** — any failed test or build automatically blocks deployment.
6. The **AutoDeploy Dashboard** stores and displays live status, 6-stage pipeline tracking, deployment history, and filterable logs.

---

## 3. Libraries Used & Why

### Backend (Python)
| Library | Why We Used It |
| --- | --- |
| **FastAPI** | Fast, modern REST API framework with automatic OpenAPI/Swagger docs and native async support. |
| **Uvicorn** | High-performance ASGI server to run FastAPI. |
| **SQLAlchemy 2.0** | Clean ORM for database modeling with modular support for both SQLite and PostgreSQL. |
| **Pydantic / pydantic-settings** | Strict request/response validation and typed environment-variable configuration. |
| **httpx** | Async HTTP client for calling the GitHub REST API and triggering deployment hooks. |
| **PyJWT** | Stateless JWT-based authentication and session management. |
| **bcrypt** | Industry-standard password hashing. |
| **cryptography (Fernet)** | Encrypts stored GitHub tokens, webhook secrets, and deploy hooks at rest. |
| **pytest / pytest-asyncio** | Automated unit and integration testing for API routes, webhooks, and CI gates. |
| **ruff** | Extremely fast Python linter for code quality checks inside CI. |

### Frontend (TypeScript)
| Library | Why We Used It |
| --- | --- |
| **React 18** | Component-based UI for a responsive, stateful dashboard. |
| **TypeScript** | Compile-time type safety matching backend API schemas. |
| **Vite** | Fast dev server, API proxying, and optimized production bundling. |
| **Tailwind CSS v4** | Utility-first styling for a clean, minimalist dark SaaS UI. |
| **React Router** | Client-side navigation across dashboard, repositories, pipelines, deployments, logs, and settings. |
| **Lucide React** | Crisp, consistent developer-grade iconography. |
| **Vitest + React Testing Library** | Fast automated testing for critical UI components. |

---

## 4. Technologies Used & Why

| Technology | Why We Used It |
| --- | --- |
| **GitHub Actions** | Runs builds, tests, linting, and Docker builds securely on isolated cloud runners (never executing untrusted repo code on the API server). |
| **GitHub Webhooks** | Enables event-driven automation on every `git push` and `workflow_run`. |
| **Docker & Multi-Stage Builds** | Packages the backend (non-root Python 3.13) and frontend (Nginx) into reproducible, minimal images with health checks. |
| **Docker Compose** | Spins up the full stack (backend + frontend + Nginx reverse proxy) locally with one command. |
| **Nginx** | Serves the built React SPA and reverse-proxies `/api/` traffic to FastAPI with security headers. |
| **SQLite / PostgreSQL** | SQLite for zero-setup local development; PostgreSQL for production via `DATABASE_URL`. |
| **Render Blueprint** | Free-tier-ready deployment config (`deploy/render.yaml`) for hosting the backend, frontend, and database. |

---

## 5. MVP (Minimum Viable Product)

The working MVP included in this repository covers:
- User authentication (register, login, JWT-protected routes).
- GitHub account connection (encrypted PAT storage) and repository/branch/commit management.
- HMAC-SHA256 verified GitHub webhook receiver (`push` and `workflow_run`).
- Automated **GitHub Actions CI/CD pipeline** (lint, tests, build, Docker images, gated deploy).
- 6-stage pipeline tracker: *Source Checkout → Dependency Install → Automated Testing → Code Quality → Docker Build → Deployment*.
- Persisted deployment history and filterable terminal-style execution logs.
- Dashboard analytics driven by real database records.
- Automated test suites passing for both backend (10/10) and frontend (3/3).

---

## 6. Best Point of AutoDeploy

**Strict, Honest CI/CD Enforcement.**

1. **Security-first execution:** Arbitrary repository code never runs inside the FastAPI server — it runs on isolated GitHub Actions runners with HMAC-verified webhooks and encrypted secrets.
2. **Real deployment gating:** A single failed test or lint check automatically marks deployment as `blocked` so bad code never ships.
3. **Zero fake states:** When external deploy hooks (like Render) aren't configured, AutoDeploy explicitly reports `skipped` with setup guidance instead of pretending a deployment succeeded.
