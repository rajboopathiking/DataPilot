import pydataui as pdu
import requests

from frontend.helpers import app_route, get_backend_url
from frontend.services.api_client import DataPilotAPI
from frontend.theme import MATCHA_ACCENTS


def handle_ping():
    try:
        result = DataPilotAPI(get_backend_url()).get("/track1/ping")
        pdu.session_state["track1_ping_result"] = result
        pdu.session_state["track1_ping_error"] = ""
    except requests.HTTPError as exc:
        pdu.session_state["track1_ping_error"] = f"Ping failed: {exc}"
    except requests.RequestException as exc:
        pdu.session_state["track1_ping_error"] = f"Could not reach server: {exc}"
    return None


def handle_echo():
    text = (pdu.session_state.get("track1_echo_text") or "").strip()
    if not text:
        pdu.session_state["track1_echo_error"] = "Enter some text to echo."
        return None
    try:
        result = DataPilotAPI(get_backend_url()).post(
            "/track1/echo", json={"text": text}
        )
        pdu.session_state["track1_echo_result"] = result
        pdu.session_state["track1_echo_error"] = ""
    except requests.HTTPError as exc:
        pdu.session_state["track1_echo_error"] = f"Echo failed: {exc}"
    except requests.RequestException as exc:
        pdu.session_state["track1_echo_error"] = f"Could not reach server: {exc}"
    return None


@pdu.page("/track1", title="Diagnostics — DataPilot AI", public=True)
def track1_page():
    with pdu.flex(
        direction="row",
        align="center",
        justify="between",
        wrap=True,
        gap="md",
        style={"width": "100%"},
    ):
        with pdu.box():
            pdu.badge("DIAGNOSTICS", color=MATCHA_ACCENTS["sage"], variant="subtle")
            pdu.header("Track 1 — Client/Server Test", font="serif")
            pdu.caption("Verify client-to-server communication with the FastAPI backend.")
        pdu.theme_toggle()

    pdu.divider()

    # Server ping
    with pdu.card(shadow="sm"):
        pdu.subheader("Server Ping")
        pdu.caption("Call GET /track1/ping to confirm the server responds.")
        pdu.button(
            "Ping Server",
            on_click=handle_ping,
            type="primary",
            variant="primary",
        )
        if pdu.session_state.get("track1_ping_result"):
            pdu.success(f"Response: {pdu.session_state['track1_ping_result']}")
        if pdu.session_state.get("track1_ping_error"):
            pdu.error(pdu.session_state["track1_ping_error"])

    pdu.divider()

    # Client echo
    with pdu.card(shadow="sm"):
        pdu.subheader("Client Echo")
        pdu.caption("Send text from the client and receive it back from the server.")
        with pdu.form("track1_echo_form", border=False):
            pdu.text_input(
                "Message",
                value=pdu.session_state.get("track1_echo_text", ""),
                key="track1_echo_text",
                placeholder="Type something...",
                style={"width": "100%"},
            )
            pdu.button(
                "Send to Server",
                on_click=handle_echo,
                type="primary",
                variant="primary",
                full_width=True,
            )
        if pdu.session_state.get("track1_echo_result"):
            res = pdu.session_state["track1_echo_result"]
            pdu.success(f"Echo: {res.get('echo', '')} (length: {res.get('length', 0)})")
        if pdu.session_state.get("track1_echo_error"):
            pdu.error(pdu.session_state["track1_echo_error"])

    pdu.spacer(height=8)
    with pdu.flex(direction="row", gap="sm", wrap=True):
        pdu.link_button(
            "Back to Dashboard",
            url=app_route("/"),
            new_tab=False,
            type="secondary",
        )
        pdu.link_button(
            "Sign In",
            url=app_route("/login"),
            new_tab=False,
            type="secondary",
        )
