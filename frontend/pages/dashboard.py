import csv
import io
import mimetypes

import pydataui as pdu
import requests

from frontend.helpers import (
    DEFAULT_BACKEND_URL,
    app_route,
    extract_http_error,
    get_api,
    require_auth,
)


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
        ["ID", "Filename", "Content Type", "Size (bytes)", "Status", "Uploaded", "Error"]
    )
    for doc in documents:
        writer.writerow([
            doc.get("id", ""),
            doc.get("original_filename", ""),
            doc.get("content_type", ""),
            doc.get("file_size", 0),
            doc.get("status", ""),
            doc.get("created_at", ""),
            doc.get("error_message") or "",
        ])
    return output.getvalue()


def _load_documents() -> None:
    try:
        pdu.session_state["documents"] = get_api().list_documents()
        pdu.session_state["document_error"] = ""
    except requests.HTTPError as exc:
        if exc.response is not None and exc.response.status_code == 401:
            pdu.session_state["document_error"] = "Session expired. Please sign out and sign in again."
        else:
            pdu.session_state["document_error"] = extract_http_error(exc)
    except requests.RequestException as exc:
        pdu.session_state["document_error"] = f"Could not connect to FastAPI: {exc}"


def handle_refresh():
    _load_documents()
    return pdu.rerun()


def handle_toggle_sidebar():
    pdu.session_state["sidebar_open"] = not pdu.session_state.get("sidebar_open", True)
    return pdu.rerun()


def handle_logout():
    for key in (
        "access_token",
        "current_user",
        "organization_slug",
        "documents",
        "document_error",
        "pending_upload",
        "upload_message",
        "login_error",
        "register_error",
    ):
        pdu.session_state.pop(key, None)
    return pdu.switch_page(app_route("/login"))


def handle_file_selected(upload):
    if upload is None:
        return pdu.rerun()

    try:
        filename = getattr(upload, "filename", None) or getattr(upload, "name", "uploaded_document")
        content = _read_upload_bytes(upload)
        if not content:
            raise ValueError("The selected file is empty.")

        content_type = (
            getattr(upload, "content_type", None)
            or mimetypes.guess_type(filename)[0]
            or "application/octet-stream"
        )
        pdu.session_state["pending_upload"] = {
            "filename": filename,
            "content": content,
            "content_type": content_type,
        }
        pdu.session_state["upload_message"] = f"Selected {filename} successfully."
    except Exception as exc:
        pdu.session_state["pending_upload"] = None
        pdu.session_state["upload_message"] = str(exc)

    return pdu.rerun()


def handle_upload():
    pending = pdu.session_state.get("pending_upload")
    if not pending:
        pdu.session_state["upload_message"] = "Select a document before uploading."
        return pdu.rerun()

    try:
        result = get_api().upload_document(
            filename=pending["filename"],
            content=pending["content"],
            content_type=pending["content_type"],
        )
        pdu.session_state["upload_message"] = (
            f"Uploaded {result['original_filename']} (status: {result['status']})."
        )
        pdu.session_state["pending_upload"] = None
        _load_documents()
    except requests.HTTPError as exc:
        pdu.session_state["upload_message"] = f"Upload failed ({extract_http_error(exc)})"
    except requests.RequestException as exc:
        pdu.session_state["upload_message"] = f"Could not reach the backend: {exc}"

    return pdu.rerun()


@pdu.page("/", title="Dashboard — DataPilot AI", public=True)
def dashboard_page():
    redirect = require_auth()
    if redirect:
        return redirect

    user = pdu.session_state.get("current_user", {})
    org_slug = pdu.session_state.get("organization_slug", "")
    sidebar_open = pdu.session_state.get("sidebar_open", True)

    # Sidebar
    if sidebar_open:
        with pdu.sidebar():
            pdu.button(
                "« Hide Sidebar",
                on_click=handle_toggle_sidebar,
                variant="outline",
                size="sm",
            )
            pdu.title("DataPilot AI")
            pdu.caption("Enterprise document intelligence")
            pdu.theme_toggle()

            pdu.divider(label="Workspace")
            pdu.page_link(app_route("/"), label="Documents", icon="📄")
            pdu.link_button(
                "API Docs",
                url=f"{DEFAULT_BACKEND_URL}/docs",
                icon="📚",
                type="secondary",
            )

            pdu.divider(label="Account")
            pdu.write(f"**{user.get('full_name', 'Signed-in User')}**")
            if user.get("email"):
                pdu.caption(user["email"])
            if org_slug:
                pdu.badge(
                    f"{org_slug} • {user.get('role', 'member').upper()}",
                    color="violet",
                    variant="subtle",
                )

            pdu.spacer(height=8)
            pdu.button(
                "Refresh Documents",
                on_click=handle_refresh,
                type="primary",
                full_width=True,
            )
            pdu.button(
                "Sign Out",
                on_click=handle_logout,
                variant="outline",
                size="sm",
                full_width=True,
            )
    else:
        pdu.button(
            "☰ Show Sidebar",
            on_click=handle_toggle_sidebar,
            variant="outline",
            size="sm",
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
            pdu.title("Document Management")
            pdu.caption("Upload, process, and monitor your organization's documents.")
        if org_slug:
            pdu.badge(f"Workspace: {org_slug}", color="violet", variant="subtle")

    if "documents" not in pdu.session_state:
        _load_documents()

    if pdu.session_state.get("document_error"):
        pdu.error(pdu.session_state["document_error"])

    documents = pdu.session_state.get("documents", [])

    # KPI cards
    total = len(documents)
    indexed = sum(doc["status"] == "indexed" for doc in documents)
    processing = sum(doc["status"] in {"uploaded", "queued", "processing"} for doc in documents)
    failed = sum(doc["status"] == "failed" for doc in documents)

    with pdu.grid(min_column_width="200px", gap="md"):
        pdu.stat_card("Total Documents", total, icon="📄", color="violet")
        pdu.stat_card("Indexed", indexed, icon="✅", color="emerald")
        pdu.stat_card("Processing", processing, icon="⏳", color="amber")
        pdu.stat_card("Failed", failed, icon="⚠️", color="rose")

    pdu.divider()

    # Upload card
    with pdu.flex(direction="column", align="center", justify="center", style={"width": "100%"}):
        with pdu.box(style={"width": "100%", "max-width": "720px", "margin": "0 auto"}):
            with pdu.card(shadow="md"):
                with pdu.flex(
                    direction="column",
                    align="center",
                    justify="center",
                    gap="sm",
                    style={"width": "100%", "text-align": "center"},
                ):
                    pdu.subheader("Upload a document")
                    pdu.caption("Drag and drop or browse PDF, DOCX, TXT, CSV, or XLSX files.")

                with pdu.flex(
                    direction="column",
                    align="center",
                    justify="center",
                    gap="md",
                    style={
                        "width": "100%",
                        "min-height": "140px",
                        "padding": "24px",
                        "border": "2px dashed var(--pdu-color-border)",
                        "border-radius": "12px",
                        "text-align": "center",
                    },
                ):
                    pdu.caption("Choose PDF, DOCX, TXT, CSV, or XLSX")
                    pdu.file_uploader(
                        "",
                        accept=[".pdf", ".docx", ".txt", ".csv", ".xlsx"],
                        key="document_upload",
                        on_change=handle_file_selected,
                        size="lg",
                        style={
                            "width": "auto",
                            "margin": "0 auto",
                            "display": "block",
                            "cursor": "pointer",
                        },
                    )

                pending = pdu.session_state.get("pending_upload")
                if pending:
                    with pdu.flex(
                        direction="column",
                        align="center",
                        justify="center",
                        gap="sm",
                        style={"width": "100%", "text-align": "center"},
                    ):
                        pdu.write(
                            f"Selected: **{pending['filename']}** "
                            f"({len(pending['content']) / 1024:.1f} KB)"
                        )
                        pdu.button(
                            "Upload and process",
                            on_click=handle_upload,
                            type="primary",
                            size="lg",
                        )

                if pdu.session_state.get("upload_message"):
                    pdu.info(pdu.session_state["upload_message"])

    pdu.divider()

    # Documents table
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
            with pdu.flex(direction="row", align="center", gap="sm"):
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

        if documents:
            rows = [
                {
                    "Filename": doc["original_filename"],
                    "Type": doc["content_type"],
                    "Size KB": round(doc["file_size"] / 1024, 2),
                    "Status": doc["status"].upper(),
                    "Uploaded": doc["created_at"],
                    "Document ID": str(doc["id"]),
                    "Error": doc.get("error_message") or "",
                }
                for doc in documents
            ]
            pdu.table(rows, sortable=True, searchable=True, paginated=True, page_size=10)
        else:
            pdu.info("No documents found. Upload your first document above.")
