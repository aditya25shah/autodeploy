import hashlib
import hmac
import json


def _sign(body: bytes, secret: str = "test-webhook-secret") -> str:
    return "sha256=" + hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


def test_webhook_rejects_invalid_signature(client, connected_repo):
    payload = {"ref": "refs/heads/main", "repository": {"full_name": connected_repo["full_name"]}}
    raw = json.dumps(payload).encode("utf-8")
    res = client.post(
        "/api/webhooks/github",
        content=raw,
        headers={
            "Content-Type": "application/json",
            "X-GitHub-Event": "push",
            "X-Hub-Signature-256": "sha256=invalid",
        },
    )
    assert res.status_code == 401


def test_webhook_ping_valid_signature(client):
    payload = {"zen": "Keep it logically awesome.", "repository": {"full_name": "octocat/hello-world"}}
    raw = json.dumps(payload).encode("utf-8")
    res = client.post(
        "/api/webhooks/github",
        content=raw,
        headers={
            "Content-Type": "application/json",
            "X-GitHub-Event": "ping",
            "X-Hub-Signature-256": _sign(raw),
        },
    )
    assert res.status_code == 200
    assert res.json()["event"] == "ping"


def test_webhook_push_triggers_pipeline(client, auth_headers, connected_repo):
    payload = {
        "ref": "refs/heads/main",
        "after": "abc1234567890",
        "repository": {"full_name": connected_repo["full_name"]},
        "head_commit": {
            "id": "abc1234567890",
            "message": "feat: add automated CI pipeline",
            "author": {"name": "Octocat"},
        },
    }
    raw = json.dumps(payload).encode("utf-8")
    res = client.post(
        "/api/webhooks/github",
        content=raw,
        headers={
            "Content-Type": "application/json",
            "X-GitHub-Event": "push",
            "X-Hub-Signature-256": _sign(raw),
            "X-GitHub-Delivery": "delivery-001",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "accepted"
    assert body["commit_sha"] == "abc1234567890"

    # Verify pipeline & 6 stages exist in DB
    detail = client.get(f"/api/pipelines/{body['pipeline_id']}", headers=auth_headers)
    assert detail.status_code == 200
    stages = detail.json()["stages"]
    assert len(stages) == 6
    assert [s["key"] for s in stages] == [
        "checkout",
        "dependencies",
        "testing",
        "quality",
        "docker_build",
        "deploy",
    ]


def test_webhook_ignores_non_deploy_branch(client, connected_repo):
    payload = {
        "ref": "refs/heads/feature/experiment",
        "after": "def987654",
        "repository": {"full_name": connected_repo["full_name"]},
    }
    raw = json.dumps(payload).encode("utf-8")
    res = client.post(
        "/api/webhooks/github",
        content=raw,
        headers={
            "Content-Type": "application/json",
            "X-GitHub-Event": "push",
            "X-Hub-Signature-256": _sign(raw),
        },
    )
    assert res.status_code == 200
    assert res.json()["status"] == "ignored"
