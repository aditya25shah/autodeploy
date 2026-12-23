import hashlib
import hmac
import json


def _sign(body: bytes, secret: str = "test-webhook-secret") -> str:
    return "sha256=" + hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


def test_failed_ci_stage_blocks_deployment(client, auth_headers, connected_repo):
    # Trigger a pipeline
    trig = client.post(
        f"/api/repositories/{connected_repo['id']}/trigger",
        headers=auth_headers,
        json={"branch": "main", "commit_sha": "deadbeef1234", "dispatch_github_actions": False},
    )
    assert trig.status_code == 201
    pipeline_id = trig.json()["id"]

    # Simulate GitHub Actions reporting a test failure
    cb_payload = {
        "pipeline_id": pipeline_id,
        "stage_key": "testing",
        "stage_status": "failed",
        "summary": "2 unit tests failed",
        "log_level": "ERROR",
        "log_message": "AssertionError in test_payment_flow",
    }
    raw = json.dumps(cb_payload).encode("utf-8")
    cb = client.post(
        "/api/pipelines/callback",
        content=raw,
        headers={"Content-Type": "application/json", "X-AutoDeploy-Signature": _sign(raw)},
    )
    assert cb.status_code == 200
    detail = cb.json()
    assert detail["status"] == "failed"
    assert detail["deployment_status"] == "blocked"

    deploy_stage = next(s for s in detail["stages"] if s["key"] == "deploy")
    assert deploy_stage["status"] == "blocked"

    # Attempt manual deployment — must be BLOCKED
    dep = client.post(f"/api/deployments/from-pipeline/{pipeline_id}", headers=auth_headers)
    assert dep.status_code == 201
    assert dep.json()["status"] == "blocked"

    # Logs endpoint returns error log
    logs = client.get(f"/api/logs?pipeline_id={pipeline_id}&level=ERROR", headers=auth_headers)
    assert logs.status_code == 200
    assert any("AssertionError" in entry["message"] for entry in logs.json())


def test_successful_ci_without_deploy_hook_skips_honestly(client, auth_headers, connected_repo):
    trig = client.post(
        f"/api/repositories/{connected_repo['id']}/trigger",
        headers=auth_headers,
        json={"branch": "main", "commit_sha": "cafebabe5678", "dispatch_github_actions": False},
    )
    assert trig.status_code == 201
    pipeline_id = trig.json()["id"]

    for key in ["checkout", "dependencies", "testing", "quality"]:
        raw = json.dumps({
            "pipeline_id": pipeline_id,
            "stage_key": key,
            "stage_status": "success",
            "log_level": "SUCCESS",
            "log_message": f"{key} passed",
        }).encode("utf-8")
        res = client.post(
            "/api/pipelines/callback",
            content=raw,
            headers={"Content-Type": "application/json", "X-AutoDeploy-Signature": _sign(raw)},
        )
        assert res.status_code == 200

    final_raw = json.dumps({
        "pipeline_id": pipeline_id,
        "stage_key": "docker_build",
        "stage_status": "success",
        "finish_pipeline": True,
        "trigger_deploy": True,
        "log_level": "SUCCESS",
        "log_message": "Docker image built",
    }).encode("utf-8")
    final_res = client.post(
        "/api/pipelines/callback",
        content=final_raw,
        headers={"Content-Type": "application/json", "X-AutoDeploy-Signature": _sign(final_raw)},
    )
    assert final_res.status_code == 200
    data = final_res.json()
    assert data["status"] == "success"
    # No fake success when RENDER_DEPLOY_HOOK_URL/DEPLOY_WEBHOOK_URL are unset
    assert data["deployment_status"] == "skipped"


def test_dashboard_analytics_reflect_database(client, auth_headers, connected_repo):
    client.post(
        f"/api/repositories/{connected_repo['id']}/trigger",
        headers=auth_headers,
        json={"branch": "main", "dispatch_github_actions": False},
    )
    res = client.get("/api/analytics/dashboard", headers=auth_headers)
    assert res.status_code == 200
    stats = res.json()
    assert stats["total_repositories"] == 1
    assert stats["total_pipelines"] == 1
    assert len(stats["deployment_trend"]) == 7
    assert stats["latest_pipeline"] is not None
