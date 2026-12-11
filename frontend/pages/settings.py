import pydataui as pdu
import requests

from frontend.helpers import (
    extract_http_error,
    get_api,
    render_app_sidebar,
    require_auth,
)
from frontend.pages.dashboard import handle_logout
from frontend.theme import MATCHA_ACCENTS


def _load_settings() -> None:
    try:
        pdu.session_state["api_settings"] = get_api().get_settings()
        pdu.session_state["settings_error"] = ""
    except requests.HTTPError as exc:
        pdu.session_state["settings_error"] = (
            f"Could not load settings ({extract_http_error(exc)})"
        )
    except requests.RequestException as exc:
        pdu.session_state["settings_error"] = (
            f"Could not reach the backend: {exc}"
        )


def handle_save_api_key():
    api_key = (pdu.session_state.get("settings_gemini_key") or "").strip()

    if len(api_key) < 10 or any(char.isspace() for char in api_key):
        pdu.session_state["settings_status"] = "error"
        pdu.session_state["settings_message"] = (
            "Enter a valid Gemini API key (no spaces)."
        )
        return None

    try:
        pdu.session_state["api_settings"] = get_api().update_settings(api_key)
        pdu.session_state["settings_gemini_key"] = ""
        pdu.session_state["settings_status"] = "success"
        pdu.session_state["settings_message"] = (
            "Gemini API key saved for your organization."
        )
    except requests.HTTPError as exc:
        pdu.session_state["settings_status"] = "error"
        pdu.session_state["settings_message"] = (
            f"Could not save the key ({extract_http_error(exc)})"
        )
    except requests.RequestException as exc:
        pdu.session_state["settings_status"] = "error"
        pdu.session_state["settings_message"] = (
            f"Could not reach the backend: {exc}"
        )

    return None


def handle_test_api_key():
    api_key = (pdu.session_state.get("settings_gemini_key") or "").strip() or None

    try:
        get_api().test_gemini_key(api_key)
        pdu.session_state["settings_status"] = "success"
        pdu.session_state["settings_message"] = (
            "Google accepted the Gemini API key."
        )
    except requests.HTTPError as exc:
        pdu.session_state["settings_status"] = "error"
        pdu.session_state["settings_message"] = (
            f"Key validation failed ({extract_http_error(exc)})"
        )
    except requests.RequestException as exc:
        pdu.session_state["settings_status"] = "error"
        pdu.session_state["settings_message"] = (
            f"Could not reach the backend: {exc}"
        )

    return None


def handle_remove_api_key():
    try:
        pdu.session_state["api_settings"] = get_api().delete_settings()
        pdu.session_state["settings_gemini_key"] = ""
        pdu.session_state["settings_status"] = "success"
        pdu.session_state["settings_message"] = (
            "Personal Gemini API key removed. The server key, if any, is used instead."
        )
    except requests.HTTPError as exc:
        pdu.session_state["settings_status"] = "error"
        pdu.session_state["settings_message"] = (
            f"Could not remove the key ({extract_http_error(exc)})"
        )
    except requests.RequestException as exc:
        pdu.session_state["settings_status"] = "error"
        pdu.session_state["settings_message"] = (
            f"Could not reach the backend: {exc}"
        )

    return None


def _render_feedback() -> None:
    message = pdu.session_state.get("settings_message")
    if not message:
        return

    status = pdu.session_state.get("settings_status", "info")
    if status == "success":
        pdu.success(message)
    elif status == "error":
        pdu.error(message)
    else:
        pdu.info(message)


_SOURCE_LABELS = {
    "organization": "Using your organization's API key",
    "deployment": "Using the server's shared API key",
    "none": "No Gemini API key configured",
}


@pdu.page("/settings", title="Settings — DataPilot AI", public=True)
def settings_page():
    redirect = require_auth()
    if redirect:
        return redirect

    user = pdu.session_state.get("current_user", {}) or {}
    org_slug = pdu.session_state.get("organization_slug", "")
    is_manager = str(user.get("role", "")).lower() in {"owner", "admin"}

    if (
        "api_settings" not in pdu.session_state
        and not pdu.session_state.get("settings_error")
    ):
        _load_settings()

    render_app_sidebar(
        active="settings",
        user=user,
        organization_slug=org_slug,
        on_sign_out=handle_logout,
    )

    with pdu.flex(
        direction="row",
        align="center",
        justify="between",
        wrap=True,
        gap="md",
        style={"width": "100%"},
    ):
        with pdu.box():
            pdu.header("Settings", font="serif")
            pdu.caption(
                "Bring your own Gemini API key to power document indexing and chat."
            )
        pdu.badge(
            "BYOK",
            color=MATCHA_ACCENTS["sage"],
            variant="subtle",
        )

    pdu.spacer(height=8)

    if pdu.session_state.get("settings_error"):
        pdu.error(pdu.session_state["settings_error"])

    _render_feedback()

    current = pdu.session_state.get("api_settings") or {}
    source = current.get("active_key_source", "none")

    with pdu.flex(direction="column", gap="md", style={"width": "100%"}):
        with pdu.card(
            title="Gemini API key",
            subtitle="Used for embeddings and chat completions in this organization.",
        ):
            with pdu.flex(
                direction="row",
                align="center",
                justify="between",
                wrap=True,
                gap="sm",
                style={"width": "100%"},
            ):
                pdu.write(f"**{_SOURCE_LABELS.get(source, _SOURCE_LABELS['none'])}**")
                if current.get("gemini_api_key_preview"):
                    pdu.badge(
                        current["gemini_api_key_preview"],
                        color=MATCHA_ACCENTS["primary"],
                        variant="subtle",
                    )

            if source == "none":
                pdu.warning(
                    "Add a key below (or set GEMINI_API_KEY on the server) "
                    "before uploading or querying documents."
                )

            pdu.divider()

            if is_manager:
                with pdu.form("settings_form", border=False):
                    pdu.password_input(
                        "Gemini API key",
                        value="",
                        placeholder="AIza...",
                        key="settings_gemini_key",
                        style={"width": "100%"},
                    )
                    with pdu.flex(
                        direction="row",
                        gap="sm",
                        wrap=True,
                        style={"width": "100%"},
                    ):
                        pdu.button(
                            "Save key",
                            on_click=handle_save_api_key,
                            type="primary",
                            variant="primary",
                        )
                        pdu.button(
                            "Test key",
                            on_click=handle_test_api_key,
                            variant="outline",
                        )
                        pdu.button(
                            "Remove personal key",
                            on_click=handle_remove_api_key,
                            variant="outline",
                        )

                pdu.caption(
                    "Keys are encrypted at rest, scoped to your organization, "
                    "and never returned by the API. The server's GEMINI_API_KEY "
                    "is used only when no organization key is saved."
                )
            else:
                pdu.caption(
                    "Only organization owners and admins can change the API key."
                )

            pdu.link_button(
                "Get a Gemini API key",
                url="https://aistudio.google.com/apikey",
                new_tab=True,
                type="secondary",
            )
