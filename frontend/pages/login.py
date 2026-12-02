import pydataui as pdu
import requests

from frontend.helpers import (
    DEFAULT_BACKEND_URL,
    app_route,
    auth_card_header,
    extract_http_error,
    redirect_if_authenticated,
    save_auth_session,
)
from frontend.services.api_client import DataPilotAPI


def handle_login():
    org_slug = (pdu.session_state.get("login_org_slug") or "").strip()
    email = (pdu.session_state.get("login_email") or "").strip()
    password = pdu.session_state.get("login_password") or ""

    if not org_slug or not email or not password:
        pdu.session_state["login_error"] = "Organization slug, email, and password are required."
        return pdu.rerun()

    try:
        data = DataPilotAPI(DEFAULT_BACKEND_URL).login(
            organization_slug=org_slug,
            email=email,
            password=password,
        )
        save_auth_session(data, org_slug)
        pdu.session_state["login_password"] = ""
        return pdu.switch_page(app_route("/"))
    except requests.HTTPError as exc:
        pdu.session_state["login_error"] = extract_http_error(exc)
    except requests.RequestException as exc:
        pdu.session_state["login_error"] = f"Could not connect to FastAPI: {exc}"

    return pdu.rerun()


@pdu.page("/login", title="Sign In — DataPilot AI", public=True)
def login_page():
    redirect = redirect_if_authenticated()
    if redirect:
        return redirect

    with pdu.flex(
        direction="column",
        align="center",
        justify="center",
        style={"min-height": "88vh", "width": "100%"},
    ):
        with pdu.box(style={"width": "100%", "max-width": "440px", "margin": "0 auto"}):
            with pdu.card(shadow="lg", hover="glow"):
                auth_card_header(
                    title="Welcome back",
                    subtitle="Sign in to your organization workspace.",
                )

                if pdu.session_state.get("login_error"):
                    pdu.error(pdu.session_state["login_error"])

                with pdu.form("login_form", border=False):
                    pdu.text_input(
                        "Organization Slug",
                        value=pdu.session_state.get("login_org_slug", ""),
                        placeholder="e.g. acme-corp",
                        key="login_org_slug",
                        style={"width": "100%"},
                    )
                    pdu.text_input(
                        "Email",
                        value=pdu.session_state.get("login_email", ""),
                        placeholder="you@company.com",
                        key="login_email",
                        style={"width": "100%"},
                    )
                    pdu.password_input(
                        "Password",
                        placeholder="Enter your password",
                        key="login_password",
                        style={"width": "100%"},
                    )
                    pdu.button(
                        "Sign In",
                        on_click=handle_login,
                        type="primary",
                        full_width=True,
                    )

                pdu.divider(label="New to DataPilot?")
                pdu.link_button(
                    "Create an Organization",
                    url=app_route("/register"),
                    new_tab=False,
                    type="secondary",
                    style="width: 100%;",
                )
