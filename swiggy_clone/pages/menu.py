import pydataui as pdu

from swiggy_clone.data import RESTAURANTS, get_restaurant_by_id
from swiggy_clone.navbar import render_navbar
from swiggy_clone.state import (
    app_route,
    get_cart,
    get_cart_count,
    get_cart_totals,
    init_state,
    make_add_item_action,
    make_dec_item_action,
    make_inc_item_action,
)
from swiggy_clone.ui import heading, txt


@pdu.fragment
def menu_cart_fragment():
    """Partial HTMX fragment for menu items & cart controls (zero full-page reloads)."""
    rest_id = str(pdu.session_state.get("selected_restaurant_id") or RESTAURANTS[0]["id"])
    rest = get_restaurant_by_id(rest_id) or RESTAURANTS[0]
    cart = get_cart()
    menu_items = list(rest["menu"])

    # Notice if cart belongs to another restaurant
    cart_rest_id = pdu.session_state.get("cart_restaurant_id")
    if cart and cart_rest_id and cart_rest_id != rest["id"]:
        other = get_restaurant_by_id(str(cart_rest_id))
        other_name = other["name"] if other else "another restaurant"
        pdu.info(
            f"Your cart currently has items from {other_name}. Adding a dish here will start a fresh cart for {rest['name']}."
        )

    heading(
        f"Recommended Menu ({len(menu_items)})",
        level=2,
        class_name="text-xl font-bold text-slate-900",
    )

    with pdu.box(class_name="space-y-4"):
        for item in menu_items:
            item_id = str(item["id"])
            in_cart_qty = int(cart.get(item_id, {}).get("qty", 0))
            veg_show = "true" if item["is_veg"] else "!$store.pdu.menu_veg_only"

            with pdu.box(
                x_show=veg_show,
                class_name=(
                    "bg-white rounded-2xl border border-slate-200 p-5 shadow-xs "
                    "hover:border-orange-200 transition-colors"
                ),
            ):
                with pdu.flex(
                    direction="row",
                    align="center",
                    justify="between",
                    wrap=True,
                    gap="md",
                ):
                    with pdu.box(class_name="space-y-1.5 flex-1 min-w-[240px]"):
                        with pdu.flex(direction="row", align="center", gap="sm", wrap=True):
                            pdu.badge(
                                "🟢 VEG" if item["is_veg"] else "🔴 NON-VEG",
                                color="green" if item["is_veg"] else "red",
                                variant="subtle",
                            )
                            if item.get("bestseller"):
                                pdu.badge("★ Bestseller", color="amber", variant="subtle")
                            txt(
                                str(item["category"]),
                                class_name="text-xs text-slate-400 font-medium",
                            )
                        txt(
                            str(item["name"]),
                            class_name="text-base md:text-lg font-bold text-slate-900 block",
                        )
                        txt(
                            f"₹{item['price']}  •  ★ {item['rating']}",
                            class_name="text-sm font-semibold text-slate-800 block",
                        )
                        txt(
                            str(item["description"]),
                            class_name="text-xs md:text-sm text-slate-500 block",
                        )

                    # Add / Stepper controls (partial fragment swap)
                    with pdu.box(class_name="shrink-0"):
                        if in_cart_qty == 0:
                            pdu.button(
                                "ADD +",
                                on_click=make_add_item_action(str(rest["id"]), item),
                                class_name=(
                                    "!bg-white hover:!bg-emerald-50 !text-emerald-600 "
                                    "!border !border-emerald-300 !font-extrabold !rounded-xl !px-6 !py-2 !shadow-xs"
                                ),
                            )
                        else:
                            with pdu.flex(
                                direction="row",
                                align="center",
                                gap="xs",
                                class_name="bg-emerald-50 border border-emerald-300 rounded-xl p-1",
                            ):
                                pdu.button(
                                    "−",
                                    on_click=make_dec_item_action(item_id),
                                    class_name="!bg-white hover:!bg-emerald-100 !text-emerald-700 !font-bold !rounded-lg !px-3 !py-1",
                                )
                                txt(
                                    str(in_cart_qty),
                                    class_name="px-3 text-sm font-extrabold text-emerald-700",
                                )
                                pdu.button(
                                    "+",
                                    on_click=make_inc_item_action(item_id),
                                    class_name="!bg-white hover:!bg-emerald-100 !text-emerald-700 !font-bold !rounded-lg !px-3 !py-1",
                                )

    # Sticky bottom cart bar (updates inside the fragment)
    cart_count = get_cart_count()
    if cart_count > 0:
        totals = get_cart_totals()
        with pdu.box(
            class_name=(
                "sticky bottom-4 z-20 mt-6 rounded-2xl bg-emerald-600 text-white "
                "p-4 shadow-2xl border border-emerald-500"
            )
        ):
            with pdu.flex(direction="row", align="center", justify="between", wrap=True, gap="md"):
                txt(
                    f"🛒 {cart_count} item(s) • ₹{totals['item_total']}",
                    class_name="font-bold text-base text-white",
                )
                pdu.link_button(
                    "View Cart & Checkout →",
                    url=app_route("/cart"),
                    new_tab=False,
                    class_name="!bg-white !text-emerald-700 hover:!bg-emerald-50 !font-bold !rounded-xl !px-5 !py-2",
                )


@pdu.page("/menu", title="Menu — Swiggy", public=True)
def menu_page():
    init_state()
    render_navbar(active_path="/")

    rest_id = str(pdu.session_state.get("selected_restaurant_id") or RESTAURANTS[0]["id"])
    rest = get_restaurant_by_id(rest_id) or RESTAURANTS[0]

    with pdu.box(class_name="max-w-5xl mx-auto px-4 md:px-6 pb-20 space-y-6"):
        # Breadcrumb + 0ms CSR Veg Only toggle
        with pdu.flex(direction="row", align="center", justify="between", wrap=True, gap="sm"):
            pdu.link_button(
                "← Back to Restaurants",
                url=app_route("/"),
                new_tab=False,
                type="secondary",
                class_name="!bg-white hover:!bg-slate-100 !text-slate-700 !border !border-slate-200 !rounded-xl",
            )
            pdu.button(
                "🌿 Veg Only: OFF",
                x_text="$store.pdu.menu_veg_only ? '🌿 Veg Only: ON' : '🌿 Veg Only: OFF'",
                x_on_click="$store.pdu.menu_veg_only = !$store.pdu.menu_veg_only",
                x_bind_class=(
                    "$store.pdu.menu_veg_only "
                    "? '!bg-emerald-600 !text-white !rounded-full !px-4 !py-1.5 !text-xs !font-semibold' "
                    ": '!bg-white hover:!bg-emerald-50 !text-slate-700 !border !border-slate-200 !rounded-full !px-4 !py-1.5 !text-xs !font-semibold'"
                ),
                class_name="!rounded-full !px-4 !py-1.5 !text-xs",
            )

        # Restaurant Header Card
        with pdu.box(
            class_name="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden"
        ):
            with pdu.box(class_name="grid grid-cols-1 md:grid-cols-3 gap-0"):
                pdu.image(
                    rest["image"],
                    alt=str(rest["name"]),
                    use_container_width=True,
                    height=220,
                    lazy=False,
                    class_name="w-full h-52 md:h-full object-cover",
                )
                with pdu.box(class_name="md:col-span-2 p-6 space-y-4"):
                    with pdu.flex(direction="row", align="start", justify="between", gap="md"):
                        with pdu.box(class_name="space-y-1"):
                            heading(
                                str(rest["name"]),
                                level=1,
                                class_name="text-2xl md:text-3xl font-extrabold text-slate-900",
                            )
                            txt(
                                ", ".join(rest["cuisines"]),
                                class_name="text-sm text-slate-500 block",
                            )
                            txt(
                                f"📍 {rest['area']} • {rest['delivery_time']}",
                                class_name="text-xs font-medium text-slate-500 block",
                            )
                        with pdu.box(
                            class_name="bg-emerald-50 border border-emerald-200 rounded-2xl px-3 py-2 text-center shrink-0"
                        ):
                            txt(
                                f"★ {rest['rating']}",
                                class_name="text-emerald-700 font-extrabold text-base block",
                            )
                            txt(
                                f"{rest['ratings_count']} ratings",
                                class_name="text-[11px] text-emerald-600 font-medium block",
                            )

                    with pdu.flex(direction="row", align="center", gap="sm", wrap=True):
                        if rest.get("offer"):
                            pdu.badge(f"🏷️ {rest['offer']}", color="orange", variant="subtle")
                        pdu.badge(f"₹{rest['cost_for_two']} for two", color="zinc", variant="subtle")
                        if rest["is_veg_only"]:
                            pdu.badge("🌿 100% Pure Veg", color="green", variant="subtle")

        menu_cart_fragment()
