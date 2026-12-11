import pydataui as pdu
import requests

from frontend.helpers import (
    app_route,
    auth_card_header,
    extract_http_error,
    get_backend_url,
    redirect_if_authenticated,
    save_auth_session,
)
from frontend.services.api_client import DataPilotAPI


def handle_register():
    org_name = (pdu.session_state.get("reg_org_name") or "").strip()
    org_slug = (pdu.session_state.get("reg_org_slug") or "").strip()
    full_name = (pdu.session_state.get("reg_full_name") or "").strip()
    email = (pdu.session_state.get("reg_email") or "").strip()
    password = pdu.session_state.get("reg_password") or ""

    if not all([org_name, org_slug, full_name, email, password]):
        pdu.session_state["register_error"] = "All registration fields are required."
        return None

    try:
        data = DataPilotAPI(get_backend_url()).register(
            organization_name=org_name,
            organization_slug=org_slug,
            full_name=full_name,
            email=email,
            password=password,
        )
        save_auth_session(data, org_slug)
        pdu.session_state["reg_password"] = ""
        pdu.switch_page(app_route("/"))
        return None
    except requests.HTTPError as exc:
        pdu.session_state["register_error"] = extract_http_error(exc)
    except requests.RequestException as exc:
        pdu.session_state["register_error"] = f"Could not connect to FastAPI: {exc}"

    return None


@pdu.page("/register", title="Create Organization — DataPilot AI", public=True)
def register_page():
    redirect = redirect_if_authenticated()
    if redirect:
        return redirect

    with pdu.flex(
        direction="column",
        align="center",
        justify="center",
        style={"min-height": "88vh", "width": "100%"},
    ):
        with pdu.box(style={"width": "100%", "max-width": "460px", "margin": "0 auto"}):
            with pdu.card(shadow="lg", hover="glow"):
                auth_card_header(
                    title="Create workspace",
                    subtitle="Set up your organization and owner account.",
                )

                if pdu.session_state.get("register_error"):
                    pdu.error(pdu.session_state["register_error"])

                with pdu.form("register_form", border=False):
                    pdu.text_input(
                        "Organization Name",
                        value=pdu.session_state.get("reg_org_name", ""),
                        placeholder="e.g. Acme Corp",
                        key="reg_org_name",
                        style={"width": "100%"},
                    )
                    pdu.text_input(
                        "Organization Slug",
                        value=pdu.session_state.get("reg_org_slug", ""),
                        placeholder="e.g. acme-corp",
                        key="reg_org_slug",
                        style={"width": "100%"},
                    )
                    pdu.text_input(
                        "Full Name",
                        value=pdu.session_state.get("reg_full_name", ""),
                        placeholder="Your full name",
                        key="reg_full_name",
                        style={"width": "100%"},
                    )
                    pdu.text_input(
                        "Email",
                        value=pdu.session_state.get("reg_email", ""),
                        placeholder="you@company.com",
                        key="reg_email",
                        style={"width": "100%"},
                    )
                    pdu.password_input(
                        "Password",
                        placeholder="8–16 characters",
                        key="reg_password",
                        style={"width": "100%"},
                    )
                    pdu.button(
                        "Create Organization & Sign In",
                        on_click=handle_register,
                        type="primary",
                        variant="primary",
                        full_width=True,
                    )

                pdu.divider(label="Already have an account?")
                pdu.link_button(
                    "Back to Sign In",
                    url=app_route("/login"),
                    new_tab=False,
                    type="secondary",
                    style="width: 100%;",
                )
