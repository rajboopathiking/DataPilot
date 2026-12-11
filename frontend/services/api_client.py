from __future__ import annotations

from typing import Any, Optional

import requests


class DataPilotAPI:
    """Synchronous HTTP client for DataPilot FastAPI endpoints."""

    def __init__(self, base_url: str, access_token: str = ""):
        self.base_url = base_url.rstrip("/")
        self.access_token = access_token

    @property
    def headers(self) -> dict[str, str]:
        if not self.access_token:
            return {}
        return {
            "Authorization": f"Bearer {self.access_token}",
        }

    def _request(
        self,
        method: str,
        path: str,
        *,
        include_auth: bool = True,
        timeout: int = 30,
        **kwargs: Any,
    ) -> Any:
        url = f"{self.base_url}{path}"
        req_headers = dict(kwargs.pop("headers", {}) or {})
        if include_auth:
            for k, v in self.headers.items():
                req_headers.setdefault(k, v)

        response = requests.request(
            method,
            url,
            headers=req_headers,
            timeout=timeout,
            **kwargs,
        )
        response.raise_for_status()
        return response.json()

    def login(
        self,
        *,
        organization_slug: str,
        email: str,
        password: str,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/auth/login",
            include_auth=False,
            json={
                "organization_slug": organization_slug,
                "email": email,
                "password": password,
            },
        )

    def register(
        self,
        *,
        organization_name: str,
        organization_slug: str,
        full_name: str,
        email: str,
        password: str,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/auth/register",
            include_auth=False,
            json={
                "organization_name": organization_name,
                "organization_slug": organization_slug,
                "full_name": full_name,
                "email": email,
                "password": password,
            },
        )

    def get(self, path: str) -> Any:
        return self._request("GET", path)

    def post(self, path: str, *, json: Optional[dict[str, Any]] = None) -> Any:
        return self._request("POST", path, json=json)

    def list_documents(self) -> list[dict[str, Any]]:
        data = self._request("GET", "/documents/")
        return data if isinstance(data, list) else []

    def get_settings(self) -> dict[str, Any]:
        return self._request("GET", "/settings")

    def update_settings(self, gemini_api_key: str) -> dict[str, Any]:
        return self._request(
            "PUT",
            "/settings",
            json={"gemini_api_key": gemini_api_key},
        )

    def delete_settings(self) -> dict[str, Any]:
        return self._request("DELETE", "/settings")

    def test_gemini_key(self, gemini_api_key: Optional[str] = None) -> dict[str, Any]:
        payload = {"gemini_api_key": gemini_api_key} if gemini_api_key else {}
        return self._request(
            "POST",
            "/settings/test",
            json=payload,
            timeout=30,
        )

    def query_documents(
        self,
        *,
        query: str,
        thread_id: str,
        organization_id: str,
    ) -> dict[str, Any]:
        """Ask the RAG agent a question against the organization's indexed documents."""
        return self._request(
            "POST",
            "/documents/query",
            timeout=180,
            json={
                "id": thread_id,
                "query": query,
                "organization_id": organization_id,
            },
        )

    def upload_document(
        self,
        *,
        filename: str,
        content: bytes,
        content_type: str,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/documents/upload",
            timeout=120,
            files={
                "file": (filename, content, content_type),
            },
        )
