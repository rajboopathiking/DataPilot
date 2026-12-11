import os
from typing import Optional

from fastapi.responses import RedirectResponse
import pydataui as pdu
from pydataui.request import current_request
from pydataui.state import _current_root_path
import requests

from frontend.services.api_client import DataPilotAPI
from frontend.theme import MATCHA_ACCENTS

DEFAULT_BACKEND_URL = "http://127.0.0.1:8000"


def app_route(path: str) -> str:
    """Resolve route path whether mounted at /ui or running standalone."""
    root = (_current_root_path.get() or "").rstrip("/")
    clean = "/" + path.lstrip("/")
    if clean == "/":
        return f"{root}/" if root else "/"
    return f"{root}{clean}"


def get_backend_url() -> str:
    """Resolve DataPilot API base URL dynamically when mounted or via env override."""
    env_url = os.environ.get("DATAPILOT_BACKEND_URL", "").strip()
    if env_url:
        return env_url.rstrip("/")

    req = current_request()
    root = (_current_root_path.get() or "").rstrip("/")
    if req is not None and root:
        netloc = getattr(req.url, "netloc", "") or ""
        scheme = getattr(req.url, "scheme", "") or "http"
        if netloc and netloc != "testserver":
            return f"{scheme}://{netloc}"

    return DEFAULT_BACKEND_URL


def get_api() -> DataPilotAPI:
    """Return an authenticated DataPilot API client for the current session."""
    return DataPilotAPI(get_backend_url(), pdu.session_state.get("access_token", ""))


def extract_http_error(exc: requests.HTTPError) -> str:
    """Format an HTTP error response (including Pydantic validation arrays) for UI display."""
    response = exc.response
    if response is None:
        return "Request failed."
    try:
        payload = response.json()
        detail = payload.get("detail", response.text) if isinstance(payload, dict) else payload
    except ValueError:
        detail = response.text

    if isinstance(detail, list):
        parts = []
        for err in detail:
            if isinstance(err, dict):
                loc = ".".join(str(x) for x in (err.get("loc") or []) if x != "body")
                msg = str(err.get("msg") or "Invalid input")
                parts.append(f"{loc}: {msg}" if loc else msg)
            else:
                parts.append(str(err))
        detail = "; ".join(parts) if parts else "Validation error"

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
    pdu.session_state.pop("_redirect_url", None)
    pdu.session_state.pop("documents", None)
    pdu.session_state.pop("datapilot_chat", None)
    pdu.session_state.pop("chat_thread_id", None)


def auth_card_header(title: str, subtitle: str) -> None:
    """Render centered branding header inside auth pages using Kyoto Matcha tokens."""
    with pdu.flex(
        direction="column",
        align="center",
        justify="center",
        gap="sm",
        style={"width": "100%", "text-align": "center"},
    ):
        pdu.badge("DATAPILOT AI", color=MATCHA_ACCENTS["primary"], variant="subtle")
        pdu.header(title, font="serif")
        pdu.caption(subtitle)
        pdu.theme_toggle()

    pdu.divider()


_PROFILE_IMAGE_KEYS = (
    "profile_image_url",
    "profile_image",
    "avatar_url",
    "avatar",
    "picture",
)


def get_profile_image_url(user: dict) -> Optional[str]:
    """Return the user's profile image URL when one is available."""
    for key in _PROFILE_IMAGE_KEYS:
        value = (user or {}).get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _sidebar_section_label(label: str) -> None:
    pdu.caption(
        label.upper(),
        style={
            "font-size": "10px",
            "letter-spacing": "0.14em",
            "font-weight": "600",
            "opacity": "0.65",
            "margin": "0 0 2px 0",
        },
    )


def render_app_sidebar(
    *,
    active: str,
    user: dict,
    organization_slug: str,
    on_sign_out,
) -> None:
    """Render the shared commercial-style sidebar navigation."""
    user = user or {}

    with pdu.sidebar():
        with pdu.flex(
            direction="column",
            gap="md",
            style={"width": "100%", "height": "100%"},
        ):
            with pdu.flex(
                direction="column",
                gap="xs",
                style={"width": "100%"},
            ):
                pdu.badge(
                    "DATAPILOT AI",
                    color=MATCHA_ACCENTS["primary"],
                    variant="subtle",
                )
                pdu.subheader("DataPilot AI", font="serif")
                pdu.caption("Enterprise document intelligence")

            pdu.divider()

            _sidebar_section_label("Workspace")
            with pdu.flex(
                direction="column",
                gap="xs",
                style={"width": "100%"},
            ):
                pdu.page_link(
                    app_route("/"),
                    label="Documents",
                )
                pdu.page_link(
                    app_route("/chatbot"),
                    label="DataPilot Chat",
                )
                pdu.page_link(
                    app_route("/settings"),
                    label="Settings",
                )

            pdu.spacer(flex=1)
            pdu.divider()

            _sidebar_section_label("Account")
            avatar_url = get_profile_image_url(user)

            if avatar_url:
                with pdu.flex(
                    direction="row",
                    align="center",
                    gap="sm",
                    style={"width": "100%"},
                ):
                    pdu.image(
                        avatar_url,
                        width=40,
                        height=40,
                        rounded=True,
                        alt=user.get("full_name", "Profile"),
                    )
                    with pdu.flex(
                        direction="column",
                        gap="xs",
                        style={"width": "100%"},
                    ):
                        pdu.write(
                            f"**{user.get('full_name', 'Signed-in User')}**"
                        )
                        if user.get("email"):
                            pdu.caption(user["email"])
            else:
                pdu.write(f"**{user.get('full_name', 'Signed-in User')}**")
                if user.get("email"):
                    pdu.caption(user["email"])

            if organization_slug:
                pdu.badge(
                    f"{organization_slug} • {str(user.get('role', 'member')).upper()}",
                    color=MATCHA_ACCENTS["sage"],
                    variant="subtle",
                )

            pdu.button(
                "Sign Out",
                on_click=on_sign_out,
                variant="outline",
                size="sm",
                full_width=True,
            )
