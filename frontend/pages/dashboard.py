# import csv
# import io
# import mimetypes
# from pathlib import Path

# import pydataui as pdu
# import requests

# from frontend.helpers import (
#     app_route,
#     extract_http_error,
#     get_api,
#     get_backend_url,
#     require_auth,
# )
# from frontend.theme import MATCHA_ACCENTS

# _CANONICAL_EXTENSION_MIMES = {
#     ".pdf": "application/pdf",
#     ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
#     ".txt": "text/plain",
#     ".csv": "text/csv",
#     ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
# }


# def _normalize_mime_type(filename: str, raw_content_type: str | None) -> str:
#     """Resolve a canonical MIME type aligned with DataPilot backend validation."""
#     ext = Path(filename).suffix.lower()
#     raw = (raw_content_type or "").split(";", 1)[0].strip().lower()
#     if ext in _CANONICAL_EXTENSION_MIMES:
#         if not raw or raw in {"application/octet-stream", "application/vnd.ms-excel"}:
#             return _CANONICAL_EXTENSION_MIMES[ext]
#         if ext == ".csv" and raw in {"text/plain", "application/csv"}:
#             return _CANONICAL_EXTENSION_MIMES[ext]
#         return raw
#     return raw or mimetypes.guess_type(filename)[0] or "application/octet-stream"


# def _read_upload_bytes(upload) -> bytes:
#     """Adapt the PyDataUI uploaded-file object to raw bytes."""
#     for method_name in ("getvalue", "read", "get_data"):
#         method = getattr(upload, method_name, None)
#         if callable(method):
#             data = method()
#             if isinstance(data, bytes):
#                 return data

#     for attr in ("content", "data", "raw_bytes", "file"):
#         value = getattr(upload, attr, None)
#         if isinstance(value, bytes):
#             return value
#         if hasattr(value, "read") and callable(value.read):
#             data = value.read()
#             if isinstance(data, bytes):
#                 return data

#     raise TypeError("Could not read raw file bytes from the PyDataUI upload object.")


# def _build_documents_csv(documents: list[dict]) -> str:
#     """Serialize document metadata rows to CSV for export."""
#     output = io.StringIO()
#     writer = csv.writer(output)
#     writer.writerow(
#         ["ID", "Filename", "Content Type", "Size (bytes)", "Status", "Uploaded", "Error"]
#     )
#     for doc in documents:
#         writer.writerow([
#             doc.get("id", ""),
#             doc.get("original_filename", ""),
#             doc.get("content_type", ""),
#             doc.get("file_size", 0),
#             doc.get("status", ""),
#             doc.get("created_at", ""),
#             doc.get("error_message") or "",
#         ])
#     return output.getvalue()


# def _load_documents() -> None:
#     try:
#         pdu.session_state["documents"] = get_api().list_documents()
#         pdu.session_state["document_error"] = ""
#     except requests.HTTPError as exc:
#         if exc.response is not None and exc.response.status_code == 401:
#             pdu.session_state["document_error"] = (
#                 "Session expired. Please sign out and sign in again."
#             )
#         else:
#             pdu.session_state["document_error"] = extract_http_error(exc)
#     except requests.RequestException as exc:
#         pdu.session_state["document_error"] = f"Could not connect to FastAPI: {exc}"


# def _clear_upload_widget_state() -> None:
#     pdu.session_state["pending_upload"] = None
#     pdu.session_state.pop("document_upload", None)
#     pdu.session_state.pop("last_uploaded_file", None)


# def handle_refresh():
#     _load_documents()
#     return None


# def handle_logout():
#     for key in (
#         "access_token",
#         "current_user",
#         "organization_slug",
#         "documents",
#         "document_error",
#         "pending_upload",
#         "document_upload",
#         "last_uploaded_file",
#         "upload_message",
#         "upload_status",
#         "login_error",
#         "register_error",
#     ):
#         pdu.session_state.pop(key, None)
#     pdu.switch_page(app_route("/login"))
#     return None


# def handle_file_selected(upload=None):
#     upload = upload or pdu.session_state.get("document_upload") or pdu.session_state.get("last_uploaded_file")
#     if upload is None:
#         return None

#     try:
#         filename = getattr(upload, "filename", None) or getattr(upload, "name", "uploaded_document")
#         content = _read_upload_bytes(upload)
#         if not content:
#             raise ValueError("The selected file is empty.")

#         content_type = _normalize_mime_type(
#             filename,
#             getattr(upload, "content_type", None),
#         )
#         pdu.session_state["pending_upload"] = {
#             "filename": filename,
#             "content": content,
#             "content_type": content_type,
#         }
#         pdu.session_state["upload_status"] = "info"
#         pdu.session_state["upload_message"] = f"Selected {filename} ({len(content) / 1024:.1f} KB) — ready to upload."
#     except Exception as exc:
#         _clear_upload_widget_state()
#         pdu.session_state["upload_status"] = "error"
#         pdu.session_state["upload_message"] = str(exc)

#     return None


# def handle_clear_upload():
#     _clear_upload_widget_state()
#     pdu.session_state["upload_message"] = ""
#     pdu.session_state["upload_status"] = ""
#     return None


# def handle_upload():
#     pending = pdu.session_state.get("pending_upload")
#     if not pending:
#         pdu.session_state["upload_status"] = "warning"
#         pdu.session_state["upload_message"] = "Select a document before uploading."
#         return None

#     try:
#         result = get_api().upload_document(
#             filename=pending["filename"],
#             content=pending["content"],
#             content_type=pending["content_type"],
#         )
#         _clear_upload_widget_state()
#         pdu.session_state["upload_status"] = "success"
#         pdu.session_state["upload_message"] = (
#             f"Uploaded {result.get('original_filename', pending['filename'])} "
#             f"(status: {result.get('status', 'uploaded')})."
#         )
#         _load_documents()
#     except requests.HTTPError as exc:
#         pdu.session_state["upload_status"] = "error"
#         pdu.session_state["upload_message"] = f"Upload failed ({extract_http_error(exc)})"
#     except requests.RequestException as exc:
#         pdu.session_state["upload_status"] = "error"
#         pdu.session_state["upload_message"] = f"Could not reach the backend: {exc}"

#     return None


# def _render_upload_feedback() -> None:
#     msg = pdu.session_state.get("upload_message")
#     if not msg:
#         return
#     status = pdu.session_state.get("upload_status", "info")
#     if status == "success":
#         pdu.success(msg)
#     elif status == "error":
#         pdu.error(msg)
#     elif status == "warning":
#         pdu.warning(msg)
#     else:
#         pdu.info(msg)


# @pdu.page("/", title="Dashboard — DataPilot AI", public=True)
# def dashboard_page():
#     redirect = require_auth()
#     if redirect:
#         return redirect

#     user = pdu.session_state.get("current_user", {}) or {}
#     org_slug = pdu.session_state.get("organization_slug", "")
#     backend_url = get_backend_url()

#     # Sidebar (uses PyDataUI built-in collapsible shell toggle & Cmd/Ctrl+B shortcut)
#     with pdu.sidebar():
#         pdu.badge("DATAPILOT AI", color=MATCHA_ACCENTS["primary"], variant="subtle")
#         pdu.subheader("DataPilot AI", font="serif")
#         pdu.caption("Enterprise document intelligence")
#         pdu.theme_toggle()

#         pdu.divider(label="Workspace")
#         pdu.page_link(app_route("/"), label="Documents", icon="📄")
#         pdu.page_link(app_route("/track1"), label="Diagnostics", icon="🩺")
#         pdu.link_button(
#             "API Docs",
#             url=f"{backend_url}/docs",
#             icon="📚",
#             type="secondary",
#         )

#         pdu.divider(label="Account")
#         pdu.write(f"**{user.get('full_name', 'Signed-in User')}**")
#         if user.get("email"):
#             pdu.caption(user["email"])
#         if org_slug:
#             pdu.badge(
#                 f"{org_slug} • {str(user.get('role', 'member')).upper()}",
#                 color=MATCHA_ACCENTS["sage"],
#                 variant="subtle",
#             )

#         pdu.spacer(height=8)
#         pdu.button(
#             "Refresh Documents",
#             on_click=handle_refresh,
#             type="primary",
#             variant="primary",
#             full_width=True,
#         )
#         pdu.button(
#             "Sign Out",
#             on_click=handle_logout,
#             variant="outline",
#             size="sm",
#             full_width=True,
#         )

#     # Page header
#     with pdu.flex(
#         direction="row",
#         align="center",
#         justify="between",
#         wrap=True,
#         gap="md",
#         style={"width": "100%"},
#     ):
#         with pdu.box():
#             pdu.header("Document Management", font="serif")
#             pdu.caption("Upload, process, and monitor your organization's documents.")
#         if org_slug:
#             pdu.badge(f"Workspace: {org_slug}", color=MATCHA_ACCENTS["primary"], variant="subtle")

#     if "documents" not in pdu.session_state:
#         _load_documents()

#     if pdu.session_state.get("document_error"):
#         pdu.error(pdu.session_state["document_error"])

#     documents = pdu.session_state.get("documents", []) or []

#     # KPI cards styled with Kyoto Matcha palette
#     total = len(documents)
#     indexed = sum(doc.get("status") == "indexed" for doc in documents)
#     processing = sum(
#         doc.get("status") in {"uploaded", "queued", "processing"}
#         for doc in documents
#     )
#     failed = sum(doc.get("status") == "failed" for doc in documents)

#     with pdu.grid(min_column_width="200px", gap="md"):
#         pdu.stat_card("Total Documents", total, icon="📄", color=MATCHA_ACCENTS["primary"])
#         pdu.stat_card("Indexed", indexed, icon="✅", color=MATCHA_ACCENTS["sage"])
#         pdu.stat_card("Processing", processing, icon="⏳", color=MATCHA_ACCENTS["amber"])
#         pdu.stat_card("Failed", failed, icon="⚠️", color=MATCHA_ACCENTS["rose"])

#     pdu.divider()

#     # Upload card
#     with pdu.flex(direction="column", align="center", justify="center", style={"width": "100%"}):
#         with pdu.box(style={"width": "100%", "max-width": "720px", "margin": "0 auto"}):
#             with pdu.card(shadow="md"):
#                 with pdu.flex(
#                     direction="column",
#                     align="center",
#                     justify="center",
#                     gap="sm",
#                     style={"width": "100%", "text-align": "center"},
#                 ):
#                     pdu.subheader("Upload a document")
#                     pdu.caption("Drag and drop or browse PDF, DOCX, TXT, CSV, or XLSX files (up to 20 MB).")

#                 with pdu.flex(
#                     direction="column",
#                     align="center",
#                     justify="center",
#                     gap="md",
#                     style={
#                         "width": "100%",
#                         "min-height": "140px",
#                         "padding": "24px",
#                         "border": "2px dashed var(--pdu-color-border)",
#                         "border-radius": "12px",
#                         "text-align": "center",
#                     },
#                 ):
#                     pdu.caption("Choose PDF, DOCX, TXT, CSV, or XLSX")
#                     pdu.file_uploader(
#                         "",
#                         accept=[".pdf", ".docx", ".txt", ".csv", ".xlsx"],
#                         key="document_upload",
#                         on_change=handle_file_selected,
#                         size="lg",
#                         style={
#                             "width": "auto",
#                             "margin": "0 auto",
#                             "display": "block",
#                             "cursor": "pointer",
#                         },
#                     )

#                 pending = pdu.session_state.get("pending_upload")
#                 if pending:
#                     with pdu.flex(
#                         direction="column",
#                         align="center",
#                         justify="center",
#                         gap="sm",
#                         style={"width": "100%", "text-align": "center"},
#                     ):
#                         pdu.write(
#                             f"Selected: **{pending['filename']}** "
#                             f"({len(pending['content']) / 1024:.1f} KB)"
#                         )
#                         with pdu.flex(direction="row", align="center", justify="center", gap="sm", wrap=True):
#                             pdu.button(
#                                 "Upload and process",
#                                 on_click=handle_upload,
#                                 type="primary",
#                                 variant="primary",
#                                 size="lg",
#                             )
#                             pdu.button(
#                                 "Clear selection",
#                                 on_click=handle_clear_upload,
#                                 variant="outline",
#                                 size="lg",
#                             )

#                 _render_upload_feedback()

#     pdu.divider()

#     # Documents table
#     with pdu.card(shadow="sm"):
#         with pdu.flex(
#             direction="row",
#             align="center",
#             justify="between",
#             wrap=True,
#             gap="md",
#             style={"width": "100%"},
#         ):
#             pdu.subheader("Your documents")
#             with pdu.flex(direction="row", align="center", gap="sm"):
#                 pdu.button(
#                     "Refresh",
#                     on_click=handle_refresh,
#                     variant="outline",
#                     size="sm",
#                 )
#                 if documents:
#                     pdu.download_button(
#                         label="Export CSV",
#                         data=_build_documents_csv(documents),
#                         file_name="documents.csv",
#                         mime="text/csv",
#                     )

#         if documents:
#             rows = [
#                 {
#                     "Filename": doc.get("original_filename", ""),
#                     "Type": doc.get("content_type", ""),
#                     "Size KB": round((doc.get("file_size") or 0) / 1024, 2),
#                     "Status": str(doc.get("status", "unknown")).upper(),
#                     "Uploaded": doc.get("created_at", ""),
#                     "Document ID": str(doc.get("id", "")),
#                     "Error": doc.get("error_message") or "",
#                 }
#                 for doc in documents
#             ]
#             pdu.table(rows, sortable=True, searchable=True, paginated=True, page_size=10)
#         else:
#             pdu.info("No documents found. Upload your first document above.")





import csv
import io
import mimetypes
import uuid
from html import escape
from pathlib import Path

import pydataui as pdu
import requests

from frontend.helpers import (
    app_route,
    extract_http_error,
    get_api,
    get_profile_image_url,
    render_app_sidebar,
    require_auth,
)
from frontend.theme import MATCHA_ACCENTS

_CANONICAL_EXTENSION_MIMES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".txt": "text/plain",
    ".csv": "text/csv",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}

_TRANSPARENT_AVATAR = (
    "data:image/svg+xml;charset=utf-8,"
    "%3Csvg xmlns='http://www.w3.org/2000/svg' width='32' height='32'/%3E"
)


def _normalize_mime_type(filename: str, raw_content_type: str | None) -> str:
    """Resolve a canonical MIME type aligned with DataPilot backend validation."""
    ext = Path(filename).suffix.lower()
    raw = (raw_content_type or "").split(";", 1)[0].strip().lower()
    if ext in _CANONICAL_EXTENSION_MIMES:
        if not raw or raw in {"application/octet-stream", "application/vnd.ms-excel"}:
            return _CANONICAL_EXTENSION_MIMES[ext]
        if ext == ".csv" and raw in {"text/plain", "application/csv"}:
            return _CANONICAL_EXTENSION_MIMES[ext]
        return raw
    return raw or mimetypes.guess_type(filename)[0] or "application/octet-stream"


def _read_upload_bytes(upload) -> bytes:
    """Adapt the PyDataUI uploaded-file object to raw bytes."""
    for method_name in ("getvalue", "read", "get_data"):
        method = getattr(upload, method_name, None)
        if callable(method):
            data = method()
            if isinstance(data, bytes):
                return data

    for attr in ("content", "data", "raw_bytes", "file"):
        value = getattr(upload, attr, None)
        if isinstance(value, bytes):
            return value
        if hasattr(value, "read") and callable(value.read):
            data = value.read()
            if isinstance(data, bytes):
                return data

    raise TypeError("Could not read raw file bytes from the PyDataUI upload object.")


def _build_documents_csv(documents: list[dict]) -> str:
    """Serialize document metadata rows to CSV for export."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        ["Filename", "Content Type", "Size (bytes)", "Status", "Uploaded"]
    )
    for doc in documents:
        writer.writerow([
            doc.get("original_filename", ""),
            doc.get("content_type", ""),
            doc.get("file_size", 0),
            doc.get("status", ""),
            doc.get("created_at", ""),
        ])
    return output.getvalue()


def _load_documents() -> None:
    try:
        pdu.session_state["documents"] = get_api().list_documents()
        pdu.session_state["document_error"] = ""
    except requests.HTTPError as exc:
        if exc.response is not None and exc.response.status_code == 401:
            pdu.session_state["document_error"] = (
                "Session expired. Please sign out and sign in again."
            )
        else:
            pdu.session_state["document_error"] = extract_http_error(exc)
    except requests.RequestException as exc:
        pdu.session_state["document_error"] = f"Could not connect to FastAPI: {exc}"


def _clear_upload_widget_state() -> None:
    pdu.session_state["pending_upload"] = None
    pdu.session_state.pop("document_upload", None)
    pdu.session_state.pop("last_uploaded_file", None)


def handle_refresh():
    _load_documents()
    return None


def handle_toggle_upload():
    """Show or hide the compact upload panel on the dashboard."""
    is_open = pdu.session_state.get("show_upload_panel", False)
    pdu.session_state["show_upload_panel"] = not is_open
    return None


def handle_close_upload():
    """Close the upload panel and discard any unsubmitted selection."""
    _clear_upload_widget_state()
    pdu.session_state["show_upload_panel"] = False
    pdu.session_state["upload_message"] = ""
    pdu.session_state["upload_status"] = ""
    return None


def handle_logout():
    for key in (
        "access_token",
        "current_user",
        "organization_slug",
        "documents",
        "document_error",
        "pending_upload",
        "document_upload",
        "last_uploaded_file",
        "upload_message",
        "upload_status",
        "show_upload_panel",
        "datapilot_chat",
        "chat_thread_id",
        "api_settings",
        "settings_gemini_key",
        "settings_message",
        "settings_status",
        "settings_error",
        "login_error",
        "register_error",
    ):
        pdu.session_state.pop(key, None)
    pdu.switch_page(app_route("/login"))
    return None


def handle_file_selected(upload=None):
    upload = upload or pdu.session_state.get("document_upload") or pdu.session_state.get("last_uploaded_file")
    if upload is None:
        return None

    try:
        filename = getattr(upload, "filename", None) or getattr(upload, "name", "uploaded_document")
        content = _read_upload_bytes(upload)
        if not content:
            raise ValueError("The selected file is empty.")

        content_type = _normalize_mime_type(
            filename,
            getattr(upload, "content_type", None),
        )
        pdu.session_state["pending_upload"] = {
            "filename": filename,
            "content": content,
            "content_type": content_type,
        }
        pdu.session_state["upload_status"] = "info"
        pdu.session_state["upload_message"] = f"Selected {filename} ({len(content) / 1024:.1f} KB) — ready to upload."
    except Exception as exc:
        _clear_upload_widget_state()
        pdu.session_state["upload_status"] = "error"
        pdu.session_state["upload_message"] = str(exc)

    return None


def handle_clear_upload():
    _clear_upload_widget_state()
    pdu.session_state["upload_message"] = ""
    pdu.session_state["upload_status"] = ""
    return None


def handle_upload():
    pending = pdu.session_state.get("pending_upload")
    if not pending:
        pdu.session_state["upload_status"] = "warning"
        pdu.session_state["upload_message"] = "Select a document before uploading."
        return None

    try:
        result = get_api().upload_document(
            filename=pending["filename"],
            content=pending["content"],
            content_type=pending["content_type"],
        )
        _clear_upload_widget_state()
        pdu.session_state["show_upload_panel"] = False
        pdu.session_state["upload_status"] = "success"
        pdu.session_state["upload_message"] = (
            f"Uploaded {result.get('original_filename', pending['filename'])} "
            f"(status: {result.get('status', 'uploaded')})."
        )
        _load_documents()
    except requests.HTTPError as exc:
        pdu.session_state["upload_status"] = "error"
        pdu.session_state["upload_message"] = f"Upload failed ({extract_http_error(exc)})"
    except requests.RequestException as exc:
        pdu.session_state["upload_status"] = "error"
        pdu.session_state["upload_message"] = f"Could not reach the backend: {exc}"

    return None


def _render_upload_feedback() -> None:
    msg = pdu.session_state.get("upload_message")
    if not msg:
        return
    status = pdu.session_state.get("upload_status", "info")
    if status == "success":
        pdu.success(msg)
    elif status == "error":
        pdu.error(msg)
    elif status == "warning":
        pdu.warning(msg)
    else:
        pdu.info(msg)


@pdu.page("/", title="Dashboard — DataPilot AI", public=True)
def dashboard_page():
    redirect = require_auth()
    if redirect:
        return redirect

    user = pdu.session_state.get("current_user", {}) or {}
    org_slug = pdu.session_state.get("organization_slug", "")
    render_app_sidebar(
        active="dashboard",
        user=user,
        organization_slug=org_slug,
        on_sign_out=handle_logout,
    )

    # Page header
    with pdu.flex(
        direction="row",
        align="center",
        justify="between",
        wrap=True,
        gap="md",
        style={"width": "100%"},
    ):
        with pdu.box():
            pdu.header("Document Management", font="serif")
            pdu.caption("Upload, process, and monitor your organization's documents.")
        if org_slug:
            pdu.badge(f"Workspace: {org_slug}", color=MATCHA_ACCENTS["primary"], variant="subtle")

    if "documents" not in pdu.session_state:
        _load_documents()

    if pdu.session_state.get("document_error"):
        pdu.error(pdu.session_state["document_error"])

    documents = pdu.session_state.get("documents", []) or []

    # KPI cards styled with Kyoto Matcha palette
    total = len(documents)
    indexed = sum(doc.get("status") == "indexed" for doc in documents)
    processing = sum(
        doc.get("status") in {"uploaded", "queued", "processing"}
        for doc in documents
    )
    failed = sum(doc.get("status") == "failed" for doc in documents)

    with pdu.grid(min_column_width="200px", gap="md"):
        pdu.stat_card("Total Documents", total, icon="📄", color=MATCHA_ACCENTS["primary"])
        pdu.stat_card("Indexed", indexed, icon="✅", color=MATCHA_ACCENTS["sage"])
        pdu.stat_card("Processing", processing, icon="⏳", color=MATCHA_ACCENTS["amber"])
        pdu.stat_card("Failed", failed, icon="⚠️", color=MATCHA_ACCENTS["rose"])

    pdu.divider()

    # Documents section with a compact Add Files action.
    with pdu.card(shadow="sm"):
        with pdu.flex(
            direction="row",
            align="center",
            justify="between",
            wrap=True,
            gap="md",
            style={"width": "100%"},
        ):
            pdu.subheader("Your documents")

            with pdu.flex(direction="row", align="center", gap="sm", wrap=True):
                pdu.button(
                    "＋ Add Files",
                    on_click=handle_toggle_upload,
                    type="primary",
                    variant="primary",
                    size="sm",
                )
                pdu.button(
                    "Refresh",
                    on_click=handle_refresh,
                    variant="outline",
                    size="sm",
                )
                if documents:
                    pdu.download_button(
                        label="Export CSV",
                        data=_build_documents_csv(documents),
                        file_name="documents.csv",
                        mime="text/csv",
                    )

        # Keep the upload controls hidden until the user clicks Add Files.
        if pdu.session_state.get("show_upload_panel", False):
            pdu.divider()

            with pdu.box(
                style={
                    "width": "100%",
                    "padding": "16px",
                    "border": "1px dashed var(--pdu-color-border)",
                    "border-radius": "12px",
                }
            ):
                pdu.subheader("Add documents")
                pdu.caption(
                    "Choose PDF, DOCX, TXT, CSV, or XLSX files (up to 20 MB)."
                )

                pdu.file_uploader(
                    "Choose files",
                    accept=[".pdf", ".docx", ".txt", ".csv", ".xlsx"],
                    key="document_upload",
                    on_change=handle_file_selected,
                )

                pending = pdu.session_state.get("pending_upload")
                if pending:
                    pdu.write(
                        f"Selected: **{pending['filename']}** "
                        f"({len(pending['content']) / 1024:.1f} KB)"
                    )

                    with pdu.flex(
                        direction="row",
                        align="center",
                        gap="sm",
                        wrap=True,
                    ):
                        pdu.button(
                            "Upload and process",
                            on_click=handle_upload,
                            type="primary",
                            variant="primary",
                            size="sm",
                        )
                        pdu.button(
                            "Cancel",
                            on_click=handle_close_upload,
                            variant="outline",
                            size="sm",
                        )

        # Render feedback outside the conditional panel so success/error
        # messages remain visible even when the panel closes.
        _render_upload_feedback()

        if documents:
            rows = [
                {
                    "Filename": doc.get("original_filename", ""),
                    "Type": doc.get("content_type", ""),
                    "Size KB": round((doc.get("file_size") or 0) / 1024, 2),
                    "Status": str(doc.get("status", "unknown")).upper(),
                    "Uploaded": doc.get("created_at", ""),
                }
                for doc in documents
            ]
            pdu.table(
                rows,
                sortable=True,
                searchable=True,
                paginated=True,
                page_size=10,
            )
        else:
            pdu.info(
                "No documents found. Click ＋ Add Files to upload your first document."
            )


def _get_chat_thread_id() -> str:
    thread_id = pdu.session_state.get("chat_thread_id")
    if not thread_id:
        thread_id = str(uuid.uuid4())
        pdu.session_state["chat_thread_id"] = thread_id
    return thread_id


def _document_title_map() -> dict[str, str]:
    documents = pdu.session_state.get("documents")
    if documents is None:
        _load_documents()
        documents = pdu.session_state.get("documents", []) or []

    titles = {}
    for doc in documents:
        doc_id = str(doc.get("id", ""))
        if doc_id:
            titles[doc_id] = doc.get("original_filename") or doc_id
    return titles


def _render_answer_sources(answer: str, citations: list[str]) -> str:
    citations = [str(citation) for citation in citations if citation]
    if not citations:
        return answer

    titles = _document_title_map()
    seen = set()
    sources = []
    for doc_id in citations:
        if doc_id in seen:
            continue
        seen.add(doc_id)
        sources.append(titles.get(doc_id, f"Document {doc_id[:8]}"))

    if not sources:
        return answer

    tags = "".join(
        (
            "<span style='display:inline-flex;align-items:center;"
            "border:1px solid var(--pdu-color-border);"
            "background:var(--pdu-color-bg-secondary, rgba(127,127,127,0.08));"
            "border-radius:9999px;padding:2px 10px;font-size:11px;"
            "font-weight:500;line-height:1.6;white-space:nowrap;'>"
            f"{escape(title)}</span>"
        )
        for title in sources
    )
    return (
        f"{answer}\n\n"
        "<div style='display:flex;flex-wrap:wrap;align-items:center;"
        "gap:6px;margin-top:12px;'>"
        "<span style='font-size:10px;letter-spacing:0.12em;"
        "text-transform:uppercase;opacity:0.6;'>Sources</span>"
        f"{tags}</div>"
    )


def handle_chat_send(message: str):
    user = pdu.session_state.get("current_user", {}) or {}
    organization_id = user.get("organization_id")
    if not organization_id:
        return (
            "Your session is missing organization information. "
            "Please sign out and sign in again."
        )

    try:
        result = get_api().query_documents(
            query=message,
            thread_id=_get_chat_thread_id(),
            organization_id=str(organization_id),
        )
    except requests.HTTPError as exc:
        if exc.response is not None and exc.response.status_code == 401:
            return "Your session has expired. Please sign out and sign in again."
        return f"I couldn't answer that right now ({extract_http_error(exc)})."
    except requests.RequestException as exc:
        return f"I couldn't reach the document service: {exc}"

    answer = (result.get("answer") or "").strip()
    if not answer:
        return "I couldn't find an answer in your indexed documents."

    return _render_answer_sources(answer, result.get("citation") or [])


def handle_chat_clear():
    """Start a fresh LangGraph conversation for the next question."""
    pdu.session_state["chat_thread_id"] = str(uuid.uuid4())
    return None


@pdu.page("/chatbot", title="Chatbot — DataPilot AI", public=True)
def chatbot():
    redirect = require_auth()
    if redirect:
        return redirect

    user = pdu.session_state.get("current_user", {}) or {}
    org_slug = pdu.session_state.get("organization_slug", "")

    render_app_sidebar(
        active="chatbot",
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
            pdu.header("Document Chat", font="serif")
            pdu.caption(
                "Ask questions grounded in your organization's indexed documents."
            )
        if org_slug:
            pdu.badge(
                f"Workspace: {org_slug}",
                color=MATCHA_ACCENTS["primary"],
                variant="subtle",
            )

    if "documents" not in pdu.session_state:
        _load_documents()

    if pdu.session_state.get("document_error"):
        pdu.error(pdu.session_state["document_error"])

    documents = pdu.session_state.get("documents", []) or []
    indexed_count = sum(doc.get("status") == "indexed" for doc in documents)

    if indexed_count == 0:
        pdu.warning(
            "No indexed documents yet. Upload and process a document on the "
            "Dashboard before asking questions."
        )
    else:
        pdu.caption(
            f"{indexed_count} indexed document{'s' if indexed_count != 1 else ''} "
            "available for retrieval."
        )

    pdu.chat(
        messages=[
            {
                "role": "assistant",
                "content": (
                    "Hi! I'm grounded in your organization's indexed documents. "
                    "Ask me a question, or pick one of the suggestions below."
                ),
            }
        ],
        on_send=handle_chat_send,
        on_clear=handle_chat_clear,
        key="datapilot_chat",
        chat_title="DataPilot AI",
        subtitle=(
            f"Grounded in {org_slug}'s document index"
            if org_slug
            else "Grounded in your document index"
        ),
        placeholder="Ask about your documents...",
        suggestions=[
            "Summarize my documents",
            "What skills and tools are listed?",
            "Which documents mention RAG?",
        ],
        user_avatar=get_profile_image_url(user) or _TRANSPARENT_AVATAR,
        height="70vh",
    )

    
