import os
import sys
from pathlib import Path

# Configure test environment BEFORE importing app modules
os.environ["DATABASE_URL"] = "sqlite:///./test_autodeploy.db"
os.environ["SECRET_KEY"] = "test-secret-key-for-pytest-only-123456"
os.environ["GITHUB_WEBHOOK_SECRET"] = "test-webhook-secret"
os.environ["RENDER_DEPLOY_HOOK_URL"] = ""
os.environ["DEPLOY_WEBHOOK_URL"] = ""

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def auth_headers(client):
    res = client.post(
        "/api/auth/register",
        json={
            "email": "engineer@autodeploy.dev",
            "username": "autodeploy-eng",
            "full_name": "AutoDeploy Engineer",
            "password": "StrongPassword123!",
        },
    )
    assert res.status_code == 201
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def connected_repo(client, auth_headers):
    res = client.post(
        "/api/repositories",
        headers=auth_headers,
        json={
            "full_name": "octocat/hello-world",
            "deploy_branch": "main",
            "workflow_file": "autodeploy-ci.yml",
            "auto_deploy": True,
        },
    )
    assert res.status_code == 201
    return res.json()
