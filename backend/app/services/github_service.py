from typing import Any

import httpx

from app.core.config import settings


class GitHubAPIError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class GitHubService:
    """Async client for GitHub REST API v3."""

    def __init__(self, access_token: str | None = None):
        self.base_url = settings.GITHUB_API_BASE_URL.rstrip("/")
        self.access_token = access_token

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "AutoDeploy-CI-Platform/1.0",
        }
        if self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"
        return headers

    async def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
    ) -> Any:
        url = f"{self.base_url}{path}"
        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                response = await client.request(
                    method,
                    url,
                    headers=self._headers(),
                    params=params,
                    json=json_body,
                )
            except httpx.RequestError as exc:
                raise GitHubAPIError(f"Failed to reach GitHub API: {exc}", status_code=502) from exc

        if response.status_code == 204:
            return None

        if response.status_code >= 400:
            detail = "GitHub API request failed"
            try:
                data = response.json()
                detail = data.get("message", detail)
            except ValueError:
                detail = response.text or detail
            raise GitHubAPIError(detail, status_code=response.status_code)

        try:
            return response.json()
        except ValueError:
            return None

    async def get_authenticated_user(self) -> dict[str, Any]:
        if not self.access_token:
            raise GitHubAPIError("GitHub access token is required", status_code=401)
        return await self._request("GET", "/user")

    async def list_repositories(self, page: int = 1, per_page: int = 50) -> list[dict[str, Any]]:
        if not self.access_token:
            raise GitHubAPIError("GitHub access token is required", status_code=401)
        data = await self._request(
            "GET",
            "/user/repos",
            params={
                "sort": "updated",
                "direction": "desc",
                "per_page": per_page,
                "page": page,
                "affiliation": "owner,collaborator,organization_member",
            },
        )
        return data or []

    async def get_repository(self, full_name: str) -> dict[str, Any]:
        return await self._request("GET", f"/repos/{full_name}")

    async def list_branches(self, full_name: str) -> list[dict[str, Any]]:
        data = await self._request("GET", f"/repos/{full_name}/branches", params={"per_page": 100})
        return data or []

    async def list_commits(self, full_name: str, branch: str | None = None, per_page: int = 15) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"per_page": per_page}
        if branch:
            params["sha"] = branch
        data = await self._request("GET", f"/repos/{full_name}/commits", params=params)
        return data or []

    async def register_webhook(
        self,
        full_name: str,
        callback_url: str,
        secret: str,
        events: list[str] | None = None,
    ) -> dict[str, Any]:
        if not self.access_token:
            raise GitHubAPIError("GitHub access token is required to register webhooks", status_code=401)
        payload = {
            "name": "web",
            "active": True,
            "events": events or ["push", "workflow_run"],
            "config": {
                "url": callback_url,
                "content_type": "json",
                "secret": secret,
                "insecure_ssl": "0",
            },
        }
        return await self._request("POST", f"/repos/{full_name}/hooks", json_body=payload)

    async def delete_webhook(self, full_name: str, hook_id: str) -> None:
        if not self.access_token or not hook_id:
            return
        await self._request("DELETE", f"/repos/{full_name}/hooks/{hook_id}")

    async def dispatch_workflow(
        self,
        full_name: str,
        workflow_file: str,
        ref: str,
        inputs: dict[str, str] | None = None,
    ) -> None:
        if not self.access_token:
            raise GitHubAPIError("GitHub access token is required to dispatch workflows", status_code=401)
        payload: dict[str, Any] = {"ref": ref}
        if inputs:
            payload["inputs"] = inputs
        await self._request(
            "POST",
            f"/repos/{full_name}/actions/workflows/{workflow_file}/dispatches",
            json_body=payload,
        )

    async def list_workflow_runs(self, full_name: str, per_page: int = 10) -> list[dict[str, Any]]:
        data = await self._request(
            "GET",
            f"/repos/{full_name}/actions/runs",
            params={"per_page": per_page},
        )
        return (data or {}).get("workflow_runs", [])
