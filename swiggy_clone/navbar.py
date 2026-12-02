import pydataui as pdu

from swiggy_clone.data import CITIES
from swiggy_clone.state import action_search, app_route, get_cart_count


def render_navbar(active_path: str = "/", *, live_csr: bool = False) -> None:
    """Sticky Tailwind Swiggy navbar; uses client=True when on Home for 0ms search/city."""
    cart_count = get_cart_count()
    orders_count = len(pdu.session_state.get("orders", []))

    with pdu.box(
        class_name=(
            "sticky top-0 z-30 w-full bg-white/95 backdrop-blur-md "
            "border-b border-orange-100 shadow-sm mb-6"
        )
    ):
        with pdu.flex(
            direction="row",
            align="center",
            justify="between",
            wrap=True,
            gap="md",
            class_name="max-w-7xl mx-auto px-4 md:px-6 py-3",
        ):
            # Brand + Location Selector (client=True for 0ms city switch)
            with pdu.flex(direction="row", align="center", gap="md", wrap=True):
                pdu.link_button(
                    "Swiggy",
                    url=app_route("/"),
                    new_tab=False,
                    icon="🛵",
                    class_name=(
                        "!bg-orange-500 hover:!bg-orange-600 !text-white "
                        "!font-extrabold !rounded-xl !px-4 !py-2 !shadow-sm"
                    ),
                )
                pdu.selectbox(
                    "",
                    options=CITIES,
                    key="selected_city",
                    client=True,
                    sync="change",
                    class_name=(
                        "text-xs md:text-sm font-semibold text-slate-700 "
                        "bg-orange-50/70 border-orange-200 rounded-xl"
                    ),
                )

            # Search bar: live 0ms CSR on Home, form submit jump on subpages
            if live_csr:
                with pdu.box(class_name="flex-1 max-w-md"):
                    pdu.text_input(
                        "",
                        value=pdu.session_state.get("search_query", ""),
                        placeholder="Instant search: biryani, pizza, Meghana Foods...",
                        key="search_query",
                        client=True,
                        sync="debounce:300ms",
                        class_name=(
                            "w-full bg-slate-50 border-slate-200 rounded-xl "
                            "focus:border-orange-500 text-sm"
                        ),
                    )
            else:
                with pdu.form("nav_search_form", border=False, class_name="flex-1 max-w-md !space-y-0"):
                    with pdu.flex(direction="row", align="center", gap="sm", class_name="w-full"):
                        pdu.text_input(
                            "",
                            value=pdu.session_state.get("search_query", ""),
                            placeholder="Search biryani, pizza, Meghana Foods...",
                            key="search_query",
                            class_name=(
                                "w-full bg-slate-50 border-slate-200 rounded-xl "
                                "focus:border-orange-500 text-sm"
                            ),
                        )
                        pdu.button(
                            "Search",
                            on_click=action_search,
                            class_name="!bg-orange-500 hover:!bg-orange-600 !text-white !rounded-xl !px-4",
                        )

            # Navigation links
            with pdu.flex(direction="row", align="center", gap="sm", wrap=True):
                nav_items = [
                    ("/", "Restaurants", "🍽️"),
                    ("/offers", "Offers", "🎁"),
                    ("/orders", f"Orders ({orders_count})" if orders_count else "Orders", "🧾"),
                    ("/cart", f"Cart ({cart_count})", "🛒"),
                ]
                for path, label, icon in nav_items:
                    is_active = active_path == path
                    if path == "/cart" and cart_count > 0:
                        cls = "!bg-emerald-600 hover:!bg-emerald-700 !text-white !rounded-xl !font-semibold"
                    elif is_active:
                        cls = "!bg-orange-100 !text-orange-700 !border !border-orange-300 !rounded-xl !font-semibold"
                    else:
                        cls = "!bg-transparent hover:!bg-slate-100 !text-slate-700 !rounded-xl"

                    pdu.link_button(
                        label,
                        url=app_route(path),
                        new_tab=False,
                        icon=icon,
                        type="secondary",
                        class_name=cls,
                    )
