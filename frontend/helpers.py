from typing import Optional

from fastapi.responses import RedirectResponse
import pydataui as pdu
from pydataui.state import _current_root_path
import requests

from frontend.services.api_client import DataPilotAPI

DEFAULT_BACKEND_URL = "http://127.0.0.1:8000"


def app_route(path: str) -> str:
    """Resolve route path whether mounted at /ui or running standalone."""
    root = (_current_root_path.get() or "").rstrip("/")
    clean = "/" + path.lstrip("/")
    if clean == "/":
        return f"{root}/" if root else "/"
    return f"{root}{clean}"


def get_api() -> DataPilotAPI:
    """Return an authenticated DataPilot API client for the current session."""
    return DataPilotAPI(DEFAULT_BACKEND_URL, pdu.session_state.get("access_token", ""))


def extract_http_error(exc: requests.HTTPError) -> str:
    """Format an HTTP error response for UI display."""
    response = exc.response
    if response is None:
        return "Request failed."
    try:
        detail = response.json().get("detail", response.text)
    except ValueError:
        detail = response.text
    return f"HTTP {response.status_code}: {detail}"


def require_auth() -> Optional[RedirectResponse]:
    """Redirect unauthenticated visitors to /login."""
    if not pdu.session_state.get("access_token"):
        return RedirectResponse(url=app_route("/login"), status_code=302)
    return None


def redirect_if_authenticated() -> Optional[RedirectResponse]:
    """Redirect already signed-in users to the dashboard."""
    if pdu.session_state.get("access_token"):
        return RedirectResponse(url=app_route("/"), status_code=302)
    return None


def save_auth_session(data: dict, organization_slug: str) -> None:
    """Persist JWT token and user profile in session state."""
    pdu.session_state["access_token"] = data["access_token"]
    pdu.session_state["current_user"] = data.get("user", {})
    pdu.session_state["organization_slug"] = organization_slug
    pdu.session_state["login_error"] = ""
    pdu.session_state["register_error"] = ""
    pdu.session_state.pop("documents", None)


def auth_card_header(title: str, subtitle: str) -> None:
    """Render centered branding header inside auth pages."""
    with pdu.flex(
        direction="column",
        align="center",
        justify="center",
        gap="sm",
        style={"width": "100%", "text-align": "center"},
    ):
        pdu.badge("DATAPILOT AI", color="violet", variant="subtle")
        pdu.title(title)
        pdu.caption(subtitle)
        pdu.theme_toggle()

    pdu.divider()
