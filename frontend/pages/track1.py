import pydataui as pdu
import requests

from frontend.helpers import DEFAULT_BACKEND_URL, app_route
from frontend.services.api_client import DataPilotAPI


def handle_ping():
    try:
        result = DataPilotAPI(DEFAULT_BACKEND_URL).get(
            "/track1/ping"
        )
        pdu.session_state["track1_ping_result"] = result
        pdu.session_state["track1_error"] = ""
    except requests.HTTPError as exc:
        pdu.session_state["track1_error"] = f"Ping failed: {exc}"
    except requests.RequestException as exc:
        pdu.session_state["track1_error"] = f"Could not reach server: {exc}"
    return pdu.rerun()


def handle_echo():
    text = (pdu.session_state.get("track1_echo_text") or "").strip()
    if not text:
        pdu.session_state["track1_error"] = "Enter some text to echo."
        return pdu.rerun()
    try:
        result = DataPilotAPI(DEFAULT_BACKEND_URL).post(
            "/track1/echo", json={"text": text}
        )
        pdu.session_state["track1_echo_result"] = result
        pdu.session_state["track1_error"] = ""
    except requests.HTTPError as exc:
        pdu.session_state["track1_error"] = f"Echo failed: {exc}"
    except requests.RequestException as exc:
        pdu.session_state["track1_error"] = f"Could not reach server: {exc}"
    return pdu.rerun()


@pdu.page("/track1", title="Track 1 Test — DataPilot AI", public=True)
def track1_page():
    pdu.title("Track 1 — Client/Server Test")
    pdu.caption("Verify client-to-server communication with the FastAPI backend.")

    pdu.divider()

    # Server ping
    with pdu.card(shadow="sm"):
        pdu.subheader("Server Ping")
        pdu.caption("Call GET /track1/ping to confirm the server responds.")
        pdu.button(
            "Ping Server",
            on_click=handle_ping,
            type="primary",
        )
        if pdu.session_state.get("track1_ping_result"):
            pdu.write(f"Response: **{pdu.session_state['track1_ping_result']}**")
        if pdu.session_state.get("track1_error"):
            pdu.error(pdu.session_state["track1_error"])

    pdu.divider()

    # Client echo
    with pdu.card(shadow="sm"):
        pdu.subheader("Client Echo")
        pdu.caption("Send text from the client and receive it back from the server.")
        pdu.text_input(
            "Message",
            key="track1_echo_text",
            placeholder="Type something...",
            style={"width": "100%"},
        )
        pdu.button(
            "Send to Server",
            on_click=handle_echo,
            type="primary",
            full_width=True,
        )
        if pdu.session_state.get("track1_echo_result"):
            res = pdu.session_state["track1_echo_result"]
            pdu.write(f"Echo: **{res.get('echo','')}** (length: {res.get('length', 0)})")
        if pdu.session_state.get("track1_error"):
            pdu.error(pdu.session_state["track1_error"])

    pdu.link_button("Back to Dashboard", url=app_route("/"), type="secondary")
