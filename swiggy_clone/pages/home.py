import json

import pydataui as pdu

from swiggy_clone.data import CATEGORIES, RESTAURANTS
from swiggy_clone.navbar import render_navbar
from swiggy_clone.state import (
    app_route,
    get_cart_count,
    get_cart_totals,
    init_state,
    make_open_restaurant_action,
)
from swiggy_clone.ui import heading, txt


def _restaurant_match_expr(rest: dict) -> str:
    """Build an Alpine CSR filter expression for a restaurant card."""
    cats_json = json.dumps(rest["categories"])
    haystack = json.dumps(
        " ".join(
            [
                str(rest["name"]),
                " ".join(rest["cuisines"]),
                str(rest["area"]),
                " ".join(m["name"] for m in rest["menu"]),
            ]
        ).lower()
    )
    veg_ok = "true" if rest["is_veg_only"] else "false"
    rating_ok = "true" if float(rest["rating"]) >= 4.5 else "false"
    fast_ok = "true" if int(rest["delivery_mins"]) <= 24 else "false"
    offer_ok = "true" if rest.get("offer") else "false"

    return (
        f"(($store.pdu.selected_category === 'All' || {cats_json}.includes($store.pdu.selected_category)) && "
        f"(!$store.pdu.filter_veg || {veg_ok}) && "
        f"(!$store.pdu.filter_rating || {rating_ok}) && "
        f"(!$store.pdu.filter_fast || {fast_ok}) && "
        f"(!$store.pdu.filter_offers || {offer_ok}) && "
        f"(!($store.pdu.search_query || '').trim() || {haystack}.includes(($store.pdu.search_query || '').trim().toLowerCase())))"
    )


RESET_CSR_EXPR = (
    "$store.pdu.search_query = ''; "
    "$store.pdu.selected_category = 'All'; "
    "$store.pdu.filter_veg = false; "
    "$store.pdu.filter_rating = false; "
    "$store.pdu.filter_fast = false; "
    "$store.pdu.filter_offers = false; "
    "$store.pdu.sort_by = 'Relevance';"
)


@pdu.page("/", title="Swiggy — Order Food Online", public=True)
def home_page():
    init_state()
    render_navbar(active_path="/", live_csr=True)

    card_exprs = [_restaurant_match_expr(r) for r in RESTAURANTS]
    visible_count_expr = " + ".join(f"({e} ? 1 : 0)" for e in card_exprs)

    with pdu.box(class_name="max-w-7xl mx-auto px-4 md:px-6 pb-16 space-y-8"):
        # Hero Offer Banner
        with pdu.box(
            class_name=(
                "rounded-3xl bg-gradient-to-r from-orange-500 via-orange-600 to-amber-500 "
                "p-6 md:p-10 text-white shadow-xl"
            )
        ):
            with pdu.flex(
                direction="row",
                align="center",
                justify="between",
                wrap=True,
                gap="lg",
            ):
                with pdu.box(class_name="space-y-3 max-w-2xl"):
                    pdu.badge(
                        "INSTANT CSR • 0MS FILTERING",
                        color="amber",
                        variant="solid",
                        class_name="!bg-white/20 !text-white !border-white/30",
                    )
                    heading(
                        "Order food & groceries. Discover best restaurants.",
                        level=1,
                        class_name="text-white text-2xl md:text-4xl font-extrabold leading-tight",
                    )
                    txt(
                        f"Delivering hot & fresh across {pdu.session_state.get('selected_city', '')}. "
                        "Use code SWIGGYIT for flat ₹75 off.",
                        x_text="'Delivering hot & fresh across ' + $store.pdu.selected_city + '. Use code SWIGGYIT for flat ₹75 off.'",
                        class_name="text-orange-50 text-sm md:text-base block",
                    )
                with pdu.flex(direction="row", gap="sm", wrap=True):
                    pdu.button(
                        "🔥 Explore Offers",
                        x_on_click="$store.pdu.filter_offers = !$store.pdu.filter_offers",
                        class_name="!bg-white !text-orange-600 hover:!bg-orange-50 !font-bold !rounded-2xl !px-5 !py-3 !shadow-md",
                    )
                    pdu.link_button(
                        "View Coupons →",
                        url=app_route("/offers"),
                        new_tab=False,
                        class_name="!bg-orange-900/30 hover:!bg-orange-900/45 !text-white !border !border-white/30 !rounded-2xl !px-5 !py-3",
                    )

        # What's on your mind? (0ms CSR Category Strip)
        with pdu.box(class_name="space-y-3"):
            heading(
                "What's on your mind?",
                level=2,
                class_name="text-xl font-bold text-slate-900",
            )
            with pdu.flex(direction="row", gap="sm", wrap=True):
                for cat in CATEGORIES:
                    name = cat["name"]
                    emoji = cat["emoji"]
                    name_js = json.dumps(name)
                    pdu.button(
                        f"{emoji} {name}",
                        x_on_click=f"$store.pdu.selected_category = {name_js}",
                        x_bind_class=(
                            f"$store.pdu.selected_category === {name_js} "
                            "? '!bg-orange-500 !text-white !border-orange-500 !shadow-md !rounded-2xl !px-4 !py-2.5 !font-semibold' "
                            ": '!bg-white hover:!bg-orange-50 !text-slate-700 !border !border-slate-200 !rounded-2xl !px-4 !py-2.5 !font-medium'"
                        ),
                        class_name="!rounded-2xl !px-4 !py-2.5",
                    )

        # 0ms CSR Filter & Sort Toolbar
        with pdu.box(
            class_name="bg-white rounded-2xl border border-slate-200 p-4 shadow-xs"
        ):
            with pdu.flex(
                direction="row",
                align="center",
                justify="between",
                wrap=True,
                gap="md",
            ):
                with pdu.flex(direction="row", align="center", gap="sm", wrap=True):
                    filters = [
                        ("filter_veg", "🌿 Pure Veg"),
                        ("filter_rating", "⭐ Ratings 4.5+"),
                        ("filter_fast", "⚡ Under 25 mins"),
                        ("filter_offers", "🏷️ Great Offers"),
                    ]
                    for key, label in filters:
                        pdu.button(
                            label,
                            x_on_click=f"$store.pdu.{key} = !$store.pdu.{key}",
                            x_bind_class=(
                                f"$store.pdu.{key} "
                                "? '!bg-slate-900 !text-white !rounded-full !px-4 !py-1.5 !text-xs !font-semibold' "
                                ": '!bg-slate-100 hover:!bg-slate-200 !text-slate-700 !rounded-full !px-4 !py-1.5 !text-xs !font-medium'"
                            ),
                            class_name="!rounded-full !px-4 !py-1.5 !text-xs",
                        )

                    pdu.button(
                        "Reset",
                        x_on_click=RESET_CSR_EXPR,
                        class_name="!bg-transparent hover:!bg-orange-50 !text-orange-600 !rounded-full !px-3 !py-1.5 !text-xs !font-semibold",
                    )

                with pdu.flex(direction="row", align="center", gap="sm"):
                    txt("Sort by:", class_name="text-xs font-semibold text-slate-500")
                    pdu.selectbox(
                        "",
                        options=[
                            "Relevance",
                            "Delivery Time",
                            "Rating: High to Low",
                            "Cost: Low to High",
                        ],
                        key="sort_by",
                        client=True,
                        class_name="text-sm rounded-xl border-slate-200 bg-slate-50",
                    )

        # Restaurant Grid Header (0ms live counter + search tag)
        with pdu.flex(direction="row", align="center", justify="between"):
            heading(
                f"Top restaurants ({len(RESTAURANTS)})",
                level=2,
                x_text=f"'Top restaurants (' + ({visible_count_expr}) + ')'",
                class_name="text-xl font-bold text-slate-900",
            )
            txt(
                "",
                x_show="($store.pdu.search_query || '').trim().length > 0",
                x_text="'Search: ' + $store.pdu.search_query",
                class_name="px-3 py-1 rounded-full text-xs font-semibold bg-orange-100 text-orange-700",
            )

        # CSR Empty State
        with pdu.box(
            x_show=f"({visible_count_expr}) === 0",
            class_name="bg-white rounded-3xl border border-slate-200 p-12 text-center space-y-4",
        ):
            heading("No restaurants match your filters", level=3, class_name="text-lg font-bold text-slate-800")
            txt(
                "Try clearing search or switching categories to explore more kitchens.",
                class_name="text-slate-500 text-sm block",
            )
            pdu.button(
                "Clear All Filters",
                x_on_click=RESET_CSR_EXPR,
                class_name="!bg-orange-500 hover:!bg-orange-600 !text-white !rounded-xl !px-5 !py-2.5",
            )

        # Restaurant Grid (0ms CSR show/hide + sort order)
        with pdu.box(
            class_name="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6"
        ):
            for idx, rest in enumerate(RESTAURANTS):
                show_expr = card_exprs[idx]
                order_expr = (
                    f"{{ order: $store.pdu.sort_by === 'Delivery Time' ? {int(rest['delivery_mins'])} "
                    f": ($store.pdu.sort_by === 'Rating: High to Low' ? {int(100 - float(rest['rating']) * 10)} "
                    f": ($store.pdu.sort_by === 'Cost: Low to High' ? {int(rest['cost_for_two'])} : {idx})) }}"
                )
                with pdu.box(
                    x_show=show_expr,
                    x_bind_style=order_expr,
                    class_name=(
                        "bg-white rounded-2xl border border-slate-200/80 shadow-sm "
                        "hover:shadow-xl hover:-translate-y-1 transition-all duration-200 "
                        "overflow-hidden flex flex-col justify-between"
                    ),
                ):
                    with pdu.box(class_name="p-3 space-y-3"):
                        pdu.image(
                            rest["image"],
                            alt=str(rest["name"]),
                            use_container_width=True,
                            height=176,
                            lazy=False,
                            class_name="w-full h-44 object-cover rounded-xl",
                        )
                        with pdu.box(class_name="px-1 space-y-1.5"):
                            with pdu.flex(direction="row", align="center", justify="between", gap="sm"):
                                txt(
                                    str(rest["name"]),
                                    class_name="text-base font-bold text-slate-900 truncate",
                                )
                                pdu.badge(
                                    f"★ {rest['rating']}",
                                    color="emerald",
                                    variant="solid",
                                    class_name="!bg-emerald-600 !text-white !text-xs",
                                )
                            with pdu.flex(direction="row", align="center", gap="sm", wrap=True):
                                txt(
                                    f"🕒 {rest['delivery_time']} • ₹{rest['cost_for_two']} for two",
                                    class_name="text-xs font-semibold text-slate-700",
                                )
                                if rest["is_veg_only"]:
                                    pdu.badge("PURE VEG", color="green", variant="subtle")
                            txt(
                                ", ".join(rest["cuisines"]),
                                class_name="text-xs text-slate-500 truncate block",
                            )
                            txt(
                                f"📍 {rest['area']}",
                                class_name="text-xs text-slate-400 block",
                            )
                    with pdu.box(class_name="px-3 pb-3 pt-1"):
                        pdu.button(
                            "View Menu →",
                            on_click=make_open_restaurant_action(str(rest["id"])),
                            full_width=True,
                            class_name="!bg-orange-500 hover:!bg-orange-600 !text-white !font-semibold !rounded-xl !py-2",
                        )

        # Bottom Cart Summary Banner
        cart_count = get_cart_count()
        if cart_count > 0:
            totals = get_cart_totals()
            with pdu.box(
                class_name=(
                    "sticky bottom-4 z-20 rounded-2xl bg-emerald-600 text-white "
                    "p-4 shadow-2xl border border-emerald-500"
                )
            ):
                with pdu.flex(direction="row", align="center", justify="between", wrap=True, gap="md"):
                    with pdu.box():
                        txt(
                            f"🛒 {cart_count} item(s) added • ₹{totals['item_total']}",
                            class_name="font-bold text-sm md:text-base text-white",
                        )
                        txt(
                            "Extra charges may apply at checkout",
                            class_name="text-emerald-100 text-xs block",
                        )
                    pdu.link_button(
                        "View Cart & Checkout →",
                        url=app_route("/cart"),
                        new_tab=False,
                        class_name="!bg-white !text-emerald-700 hover:!bg-emerald-50 !font-bold !rounded-xl !px-5 !py-2",
                    )
