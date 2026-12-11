# import os

# # Match DataPilot's 20 MB backend upload limit plus multipart overhead before initializing AppConfig.
# os.environ.setdefault("PYDATAUI_MAX_REQUEST_SIZE", str(25 * 1024 * 1024))

# import pydataui as pdu

# from frontend.theme import MATCHA_CUSTOM_CSS

# pdu.set_page_config(
#     title="DataPilot AI",
#     layout="wide",
#     theme="espresso",
#     offline=True,
#     loading_bar=True,
#     dom_morph=True,
#     instant_nav=True,
#     view_transitions=True,
# )

# # Register multipage routes
# import frontend.pages.login  # noqa: E402, F401
# import frontend.pages.register  # noqa: E402, F401
# import frontend.pages.dashboard  # noqa: E402, F401
# import frontend.pages.track1  # noqa: E402, F401

# _MOUNT_AND_FORM_SCRIPT = """
# <script>
# (function () {
#     function getMountPrefix() {
#         var path = window.location.pathname || '';
#         if (path === '/ui' || path.indexOf('/ui/') === 0) {
#             return '/ui';
#         }
#         return '';
#     }

#     document.addEventListener('htmx:configRequest', function (evt) {
#         var prefix = getMountPrefix();
#         if (!prefix || !evt.detail || !evt.detail.path) return;
#         var p = evt.detail.path;
#         if (p.indexOf('/_pdu/') === 0) {
#             evt.detail.path = prefix + p;
#         }
#     });

#     document.addEventListener('keydown', function (evt) {
#         if (evt.key !== 'Enter') return;
#         var el = evt.target;
#         if (!el || !el.form || el.tagName === 'TEXTAREA') return;
#         var form = el.closest('form.pdu-form');
#         if (!form) return;
#         var submitBtn = form.querySelector('button.pdu-btn-primary, button[type="submit"]');
#         if (submitBtn) {
#             evt.preventDefault();
#             submitBtn.click();
#         }
#     });
# })();
# </script>
# """.strip()

# _ui_app = pdu.get_app()
# _ui_app.config.palette = "matcha"
# _ui_app.config.max_request_size = max(_ui_app.config.max_request_size, 25 * 1024 * 1024)
# _ui_app.config.custom_css = MATCHA_CUSTOM_CSS
# existing_head = _ui_app.config.head or ""
# if "getMountPrefix" not in existing_head:
#     _ui_app.config.head = f"{existing_head}\n{_MOUNT_AND_FORM_SCRIPT}".strip()

# app = pdu.get_fastapi()

# if __name__ == "__main__":
#     pdu.run(port=8501)



import os

# Match DataPilot's 20 MB backend upload limit plus multipart overhead.
os.environ.setdefault(
    "PYDATAUI_MAX_REQUEST_SIZE",
    str(25 * 1024 * 1024),
)

import pydataui as pdu

from frontend.theme import MATCHA_CUSTOM_CSS


pdu.set_page_config(
    title="DataPilot AI",
    layout="wide",
    theme="cyber_neo",
    offline=True,
    loading_bar=True,
    dom_morph=True,
    instant_nav=True,
    view_transitions=True,
)

# Register application pages.
import frontend.pages.login  # noqa: E402, F401
import frontend.pages.register  # noqa: E402, F401
import frontend.pages.dashboard  # noqa: E402, F401
import frontend.pages.settings  # noqa: E402, F401

# Configure PyDataUI.
_ui_app = pdu.get_app()

_ui_app.config.palette = "espresso"

_ui_app.config.max_request_size = max(
    _ui_app.config.max_request_size,
    25 * 1024 * 1024,
)

_ui_app.config.custom_css = MATCHA_CUSTOM_CSS

# Expose the PyDataUI application through FastAPI.
app = pdu.get_fastapi()


if __name__ == "__main__":
    pdu.run(port=8501) 