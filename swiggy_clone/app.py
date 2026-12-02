import pydataui as pdu

pdu.set_page_config(
    title="Swiggy — Order Food Online",
    layout="wide",
    theme="orange",
    dark_mode=False,
)

# Register multipage Swiggy routes
import swiggy_clone.pages.home  # noqa: E402, F401
import swiggy_clone.pages.menu  # noqa: E402, F401
import swiggy_clone.pages.cart  # noqa: E402, F401
import swiggy_clone.pages.orders  # noqa: E402, F401
import swiggy_clone.pages.offers  # noqa: E402, F401

app = pdu.get_fastapi()

if __name__ == "__main__":
    pdu.run(port=8502)
