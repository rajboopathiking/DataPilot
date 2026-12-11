from __future__ import annotations

import re
import sys
from pathlib import Path
from unittest.mock import patch

import pydataui as pdu
from fastapi.testclient import TestClient
from pydataui.compiler.templates import PALETTES
from pydataui.dx import THEME_PRESETS
from pydataui.styling.theme import CURATED_THEMES
import requests

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from frontend.app import app as standalone_frontend_app
from frontend.helpers import DEFAULT_BACKEND_URL, extract_http_error, get_backend_url
from frontend.pages.dashboard import _normalize_mime_type
from main import app as main_app


def _extract_csrf_token(html: str) -> str:
    match = re.search(r'<meta name="pdu-csrf-token" content="([^"]+)"', html)
    assert match, "Missing pdu-csrf-token meta tag"
    return match.group(1)


def _extract_action_url(html: str, button_label: str) -> str:
    pattern = (
        rf'hx-post="([^"]+)"[^>]*>\s*{re.escape(button_label)}\s*</button>'
        rf'|hx-post=\'([^\']+)\'[^>]*>\s*{re.escape(button_label)}\s*</button>'
    )
    match = re.search(pattern, html)
    assert match, f"Could not find HTMX button for label {button_label!r}"
    return match.group(1) or match.group(2)


def _extract_file_callback_url(html: str) -> str:
    match = re.search(r'hx-post="([^"]+)"[^>]*name="document_upload"', html)
    if not match:
        match = re.search(r'name="document_upload"[^>]*hx-post="([^"]+)"', html)
    assert match, "Could not find file_uploader hx-post attribute"
    return match.group(1)


def test_matcha_theme_and_pydataui_version():
    assert pdu.__version__ == "2.24.0"
    assert "matcha" in CURATED_THEMES
    assert "matcha" in THEME_PRESETS
    assert "matcha" in PALETTES

    ui_app = pdu.get_app()
    assert ui_app.config.theme == "light"
    assert ui_app.config.palette == "matcha"
    assert ui_app.config.max_request_size >= 25 * 1024 * 1024


def test_mounted_and_standalone_auth_redirects_and_static_assets():
    mounted = TestClient(main_app)
    standalone = TestClient(standalone_frontend_app)

    r_mounted = mounted.get("/ui/", follow_redirects=False)
    assert r_mounted.status_code == 302
    assert r_mounted.headers["location"] == "/ui/login"

    r_standalone = standalone.get("/", follow_redirects=False)
    assert r_standalone.status_code == 302
    assert r_standalone.headers["location"] == "/login"

    login_res = mounted.get("/ui/login")
    assert login_res.status_code == 200
    assert '<html lang="en" class="">' in login_res.text
    assert 'class="dark"' not in login_res.text
    assert "#F6F8F3" in login_res.text
    assert "#3D6E4C" in login_res.text
    assert "--pdu-font-heading" in login_res.text
    assert ".pdu-btn-primary" in login_res.text
    assert "getMountPrefix" in login_res.text
    assert "/ui/register" in login_res.text
    assert pdu.get_app().config.title == "DataPilot AI"

    reg_res = mounted.get("/ui/register")
    assert reg_res.status_code == 200
    assert "/ui/login" in reg_res.text

    css_res = mounted.get("/ui/_pdu/static/css/pydataui.css")
    assert css_res.status_code == 200
    js_res = mounted.get("/ui/_pdu/static/js/htmx.min.js")
    assert js_res.status_code == 200


def test_login_validation_error_uses_dom_morph_and_success_redirects():
    client = TestClient(main_app)
    res = client.get("/ui/login")
    csrf = _extract_csrf_token(res.text)
    action_url = _extract_action_url(res.text, "Sign In")
    assert action_url.startswith("/ui/_pdu/event/ActionState/")

    err_res = client.post(
        action_url,
        data={"login_org_slug": "", "login_email": "", "login_password": ""},
        headers={"X-CSRF-Token": csrf, "HX-Request": "true"},
    )
    assert err_res.status_code == 200
    assert "HX-Refresh" not in err_res.headers
    assert "Organization slug, email, and password are required." in err_res.text

    fake_docs = [
        {
            "id": "doc-1",
            "original_filename": "Q4_Report.pdf",
            "content_type": "application/pdf",
            "file_size": 20480,
            "status": "indexed",
            "created_at": "2026-12-07T10:00:00Z",
            "error_message": None,
        }
    ]
    fake_auth = {
        "access_token": "jwt-token-123",
        "user": {"full_name": "Ada Lovelace", "email": "ada@acme.io", "role": "owner"},
    }

    with (
        patch("frontend.services.api_client.DataPilotAPI.login", return_value=fake_auth) as m_login,
        patch("frontend.services.api_client.DataPilotAPI.list_documents", return_value=fake_docs),
    ):
        ok_res = client.post(
            action_url,
            data={
                "login_org_slug": "acme-corp",
                "login_email": "ada@acme.io",
                "login_password": "password123",
            },
            headers={"X-CSRF-Token": csrf, "HX-Request": "true"},
        )
        m_login.assert_called_once_with(
            organization_slug="acme-corp",
            email="ada@acme.io",
            password="password123",
        )
        assert ok_res.status_code == 200
        assert ok_res.headers["HX-Redirect"] == "/ui/"

        dash = client.get("/ui/")
        assert dash.status_code == 200
        assert "Ada Lovelace" in dash.text
        assert "Q4_Report.pdf" in dash.text
        assert "#3D6E4C" in dash.text
        assert "#859D6A" in dash.text
        assert "pdu-dx-sidebar" in dash.text
        assert "pdu-datatable-wrapper" in dash.text
        assert "/ui/track1" in dash.text
        assert pdu.get_app().config.title == "DataPilot AI"


def test_register_validation_and_success_flow():
    client = TestClient(main_app)
    res = client.get("/ui/register")
    csrf = _extract_csrf_token(res.text)
    reg_url = _extract_action_url(res.text, "Create Organization &amp; Sign In")

    err_res = client.post(
        reg_url,
        data={"reg_org_name": "", "reg_org_slug": "", "reg_full_name": "", "reg_email": "", "reg_password": ""},
        headers={"X-CSRF-Token": csrf, "HX-Request": "true"},
    )
    assert err_res.status_code == 200
    assert "HX-Refresh" not in err_res.headers
    assert "All registration fields are required." in err_res.text

    fake_auth = {
        "access_token": "jwt-reg-789",
        "user": {"full_name": "Linus Torvalds", "email": "linus@acme.io", "role": "owner"},
    }
    with (
        patch("frontend.services.api_client.DataPilotAPI.register", return_value=fake_auth) as m_reg,
        patch("frontend.services.api_client.DataPilotAPI.list_documents", return_value=[]),
    ):
        ok_res = client.post(
            reg_url,
            data={
                "reg_org_name": "Acme Corp",
                "reg_org_slug": "acme-corp",
                "reg_full_name": "Linus Torvalds",
                "reg_email": "linus@acme.io",
                "reg_password": "password123",
            },
            headers={"X-CSRF-Token": csrf, "HX-Request": "true"},
        )
        m_reg.assert_called_once_with(
            organization_name="Acme Corp",
            organization_slug="acme-corp",
            full_name="Linus Torvalds",
            email="linus@acme.io",
            password="password123",
        )
        assert ok_res.status_code == 200
        assert ok_res.headers["HX-Redirect"] == "/ui/"


def test_dashboard_file_upload_clear_and_logout_flow():
    client = TestClient(main_app)
    login_page = client.get("/ui/login")
    csrf = _extract_csrf_token(login_page.text)
    sign_in_url = _extract_action_url(login_page.text, "Sign In")

    fake_auth = {
        "access_token": "jwt-token-456",
        "user": {"full_name": "Grace Hopper", "email": "grace@acme.io", "role": "admin"},
    }
    docs_list = []

    with (
        patch("frontend.services.api_client.DataPilotAPI.login", return_value=fake_auth),
        patch("frontend.services.api_client.DataPilotAPI.list_documents", side_effect=lambda: list(docs_list)),
        patch(
            "frontend.services.api_client.DataPilotAPI.upload_document",
            side_effect=lambda filename, content, content_type: docs_list.append({
                "id": "doc-csv-1",
                "original_filename": filename,
                "content_type": content_type,
                "file_size": len(content),
                "status": "uploaded",
                "created_at": "2026-12-07T12:00:00Z",
                "error_message": None,
            }) or docs_list[-1],
        ) as m_upload,
    ):
        client.post(
            sign_in_url,
            data={
                "login_org_slug": "acme",
                "login_email": "grace@acme.io",
                "login_password": "password123",
            },
            headers={"X-CSRF-Token": csrf, "HX-Request": "true"},
        )

        dash = client.get("/ui/")
        dash_csrf = _extract_csrf_token(dash.text)
        file_cb_url = _extract_file_callback_url(dash.text)

        sel_res = client.post(
            file_cb_url,
            files={"document_upload": ("metrics.csv", b"col1,col2\n1,2\n", "application/vnd.ms-excel")},
            headers={"X-CSRF-Token": dash_csrf, "HX-Request": "true"},
        )
        assert sel_res.status_code == 200
        assert "HX-Refresh" not in sel_res.headers
        assert "HX-Redirect" not in sel_res.headers
        assert "metrics.csv" in sel_res.text
        assert "Upload and process" in sel_res.text

        clear_url = _extract_action_url(sel_res.text, "Clear selection")
        clr_res = client.post(clear_url, headers={"X-CSRF-Token": dash_csrf, "HX-Request": "true"})
        assert clr_res.status_code == 200
        assert "Upload and process" not in clr_res.text

        sel_res_2 = client.post(
            file_cb_url,
            files={"document_upload": ("metrics.csv", b"col1,col2\n1,2\n", "application/vnd.ms-excel")},
            headers={"X-CSRF-Token": dash_csrf, "HX-Request": "true"},
        )
        upload_url = _extract_action_url(sel_res_2.text, "Upload and process")
        up_res = client.post(upload_url, headers={"X-CSRF-Token": dash_csrf, "HX-Request": "true"})
        assert up_res.status_code == 200
        assert "HX-Refresh" not in up_res.headers
        m_upload.assert_called_once_with(
            filename="metrics.csv",
            content=b"col1,col2\n1,2\n",
            content_type="text/csv",
        )
        assert "Uploaded metrics.csv (status: uploaded)." in up_res.text
        assert "Upload and process" not in up_res.text

        logout_url = _extract_action_url(up_res.text, "Sign Out")
        out_res = client.post(logout_url, headers={"X-CSRF-Token": dash_csrf, "HX-Request": "true"})
        assert out_res.status_code == 200
        assert out_res.headers["HX-Redirect"] == "/ui/login"


def test_track1_ping_echo_with_live_backend_router():
    client = TestClient(main_app)
    page = client.get("/ui/track1")
    assert page.status_code == 200
    assert "href='/ui/'" in page.text
    assert "href='/ui/' target='_blank'" not in page.text

    csrf = _extract_csrf_token(page.text)
    ping_url = _extract_action_url(page.text, "Ping Server")
    echo_url = _extract_action_url(page.text, "Send to Server")

    def forward_get(_self, path: str):
        return client.get(path).json()

    def forward_post(_self, path: str, *, json=None):
        return client.post(path, json=json).json()

    with (
        patch("frontend.services.api_client.DataPilotAPI.get", new=forward_get),
        patch("frontend.services.api_client.DataPilotAPI.post", new=forward_post),
    ):
        ping_res = client.post(ping_url, headers={"X-CSRF-Token": csrf, "HX-Request": "true"})
        assert ping_res.status_code == 200
        assert "HX-Refresh" not in ping_res.headers
        assert "pong" in ping_res.text or "ok" in ping_res.text.lower()

        echo_res = client.post(
            echo_url,
            data={"track1_echo_text": "hello matcha"},
            headers={"X-CSRF-Token": csrf, "HX-Request": "true"},
        )
        assert echo_res.status_code == 200
        assert "HX-Refresh" not in echo_res.headers
        assert "hello matcha" in echo_res.text
        assert "length: 12" in echo_res.text


def test_helpers_validation_error_and_mime_normalization():
    resp = requests.Response()
    resp.status_code = 422
    resp._content = (
        b'{"detail":[{"loc":["body","password"],"msg":"String should have at least 8 characters"}]}'
    )
    exc = requests.HTTPError("422", response=resp)
    formatted = extract_http_error(exc)
    assert formatted == "HTTP 422: password: String should have at least 8 characters"

    assert _normalize_mime_type("data.csv", "application/vnd.ms-excel") == "text/csv"
    assert _normalize_mime_type("notes.txt", "application/octet-stream") == "text/plain"
    assert _normalize_mime_type("sheet.xlsx", None) == (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    assert get_backend_url() == DEFAULT_BACKEND_URL
