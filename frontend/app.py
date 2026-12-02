import pydataui as pdu

pdu.set_page_config(
    title="DataPilot AI",
    layout="wide",
    theme="violet",
    dark_mode=True,
    offline=True,  # client-side offline (PWA service worker caches static assets)
)

# Register multipage routes
import frontend.pages.login  # noqa: E402, F401
import frontend.pages.register  # noqa: E402, F401
import frontend.pages.dashboard  # noqa: E402, F401
import frontend.pages.track1  # noqa: E402, F401

app = pdu.get_fastapi()

if __name__ == "__main__":
    pdu.run(port=8501)
