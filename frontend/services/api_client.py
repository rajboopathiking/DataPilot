import requests


class DataPilotAPI:
    def __init__(self, base_url: str, access_token: str = ""):
        self.base_url = base_url.rstrip("/")
        self.access_token = access_token

    @property
    def headers(self) -> dict:
        if not self.access_token:
            return {}
        return {
            "Authorization": f"Bearer {self.access_token}",
        }

    def login(
        self,
        *,
        organization_slug: str,
        email: str,
        password: str,
    ) -> dict:
        response = requests.post(
            f"{self.base_url}/auth/login",
            json={
                "organization_slug": organization_slug,
                "email": email,
                "password": password,
            },
            timeout=30,
        )
        response.raise_for_status()
        return response.json()

    def register(
        self,
        *,
        organization_name: str,
        organization_slug: str,
        full_name: str,
        email: str,
        password: str,
    ) -> dict:
        response = requests.post(
            f"{self.base_url}/auth/register",
            json={
                "organization_name": organization_name,
                "organization_slug": organization_slug,
                "full_name": full_name,
                "email": email,
                "password": password,
            },
            timeout=30,
        )
        response.raise_for_status()
        return response.json()

    def _request(self, method: str, path: str, **kwargs) -> dict:
        url = f"{self.base_url}{path}"
        response = requests.request(method, url, headers=self.headers, timeout=30, **kwargs)
        response.raise_for_status()
        return response.json()

    def get(self, path: str) -> dict:
        return self._request("GET", path)

    def post(self, path: str, *, json: dict | None = None) -> dict:
        return self._request("POST", path, json=json)

    def list_documents(self) -> list[dict]:
        response = requests.get(
            f"{self.base_url}/documents/",
            headers=self.headers,
            timeout=30,
        )

        response.raise_for_status()
        return response.json()

    def upload_document(
        self,
        *,
        filename: str,
        content: bytes,
        content_type: str,
    ) -> dict:
        response = requests.post(
            f"{self.base_url}/documents/upload",
            headers=self.headers,
            files={
                "file": (filename, content, content_type),
            },
            timeout=120,
        )

        response.raise_for_status()
        return response.json()
