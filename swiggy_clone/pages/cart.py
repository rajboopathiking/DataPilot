import pydataui as pdu

from swiggy_clone.data import COUPONS, get_restaurant_by_id
from swiggy_clone.navbar import render_navbar
from swiggy_clone.state import (
    action_apply_manual_coupon,
    action_clear_cart,
    action_place_order,
    action_remove_coupon,
    action_save_address,
    app_route,
    get_cart,
    get_cart_totals,
    init_state,
    make_apply_coupon_action,
    make_dec_item_action,
    make_inc_item_action,
    make_tip_action,
)
from swiggy_clone.ui import heading, txt


@pdu.fragment
def cart_checkout_fragment():
    """Partial HTMX fragment for cart items, coupons, and live bill summary."""
    cart = get_cart()

    if not cart:
        with pdu.box(
            class_name=(
                "bg-white rounded-3xl border border-slate-200 p-12 "
                "text-center max-w-xl mx-auto space-y-4 shadow-sm"
            )
        ):
            heading("Your cart is empty", level=1, class_name="text-2xl font-extrabold text-slate-900")
            txt(
                "You can go to the home page to view more restaurants and add delicious dishes.",
                class_name="text-sm text-slate-500 block",
            )
            pdu.link_button(
                "Browse Restaurants →",
                url=app_route("/"),
                new_tab=False,
                class_name="!bg-orange-500 hover:!bg-orange-600 !text-white !font-bold !rounded-xl !px-6 !py-3",
            )
        return

    rest = get_restaurant_by_id(str(pdu.session_state.get("cart_restaurant_id") or ""))
    totals = get_cart_totals()
    applied_coupon = (pdu.session_state.get("applied_coupon") or "").strip()

    with pdu.flex(direction="row", align="center", justify="between", wrap=True, gap="sm"):
        with pdu.box():
            heading("Secure Checkout", level=1, class_name="text-2xl font-extrabold text-slate-900")
            if rest:
                txt(
                    f"Ordering from {rest['name']} ({rest['area']}) • {rest['delivery_time']}",
                    class_name="text-sm text-slate-500 block",
                )
        pdu.button(
            "Clear Cart",
            on_click=action_clear_cart,
            class_name="!bg-rose-50 hover:!bg-rose-100 !text-rose-600 !border !border-rose-200 !rounded-xl !px-4 !py-2 !text-xs !font-semibold",
        )

    with pdu.box(class_name="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start mt-6"):
        # Left Column (Delivery Details + Cart Items)
        with pdu.box(class_name="lg:col-span-2 space-y-6"):
            # Delivery Address Form (client=True bindings)
            with pdu.box(class_name="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs space-y-4"):
                heading("📍 Delivery Address", level=2, class_name="text-lg font-bold text-slate-900")
                with pdu.form("address_form", border=False, class_name="!space-y-3"):
                    pdu.text_input(
                        "Street / Area",
                        value=pdu.session_state.get("delivery_address", ""),
                        key="delivery_address",
                        client=True,
                        class_name="w-full rounded-xl border-slate-200",
                    )
                    pdu.text_input(
                        "Flat / Landmark",
                        value=pdu.session_state.get("delivery_landmark", ""),
                        key="delivery_landmark",
                        client=True,
                        class_name="w-full rounded-xl border-slate-200",
                    )
                    pdu.text_input(
                        "Delivery Instructions",
                        value=pdu.session_state.get("delivery_note", ""),
                        key="delivery_note",
                        client=True,
                        class_name="w-full rounded-xl border-slate-200",
                    )
                    pdu.button(
                        "Save Delivery Details",
                        on_click=action_save_address,
                        class_name="!bg-slate-900 hover:!bg-slate-800 !text-white !rounded-xl !px-4 !py-2 !text-xs !font-semibold",
                    )

            # Cart Items Card
            with pdu.box(class_name="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs space-y-4"):
                heading("🛍️ Order Items", level=2, class_name="text-lg font-bold text-slate-900")
                for item_id, item in cart.items():
                    line_total = int(item["price"]) * int(item["qty"])
                    with pdu.flex(
                        direction="row",
                        align="center",
                        justify="between",
                        wrap=True,
                        gap="sm",
                        class_name="py-3 border-b border-slate-100 last:border-b-0",
                    ):
                        with pdu.flex(direction="row", align="center", gap="sm", class_name="flex-1"):
                            txt("🟢" if item["is_veg"] else "🔴", class_name="text-xs")
                            with pdu.box():
                                txt(str(item["name"]), class_name="font-semibold text-sm text-slate-900 block")
                                txt(f"₹{item['price']} each", class_name="text-xs text-slate-400 block")

                        with pdu.flex(
                            direction="row",
                            align="center",
                            gap="xs",
                            class_name="bg-emerald-50 border border-emerald-200 rounded-xl p-1",
                        ):
                            pdu.button(
                                "−",
                                on_click=make_dec_item_action(item_id),
                                class_name="!bg-white hover:!bg-emerald-100 !text-emerald-700 !font-bold !rounded-lg !px-2.5 !py-0.5",
                            )
                            txt(str(item["qty"]), class_name="px-2 text-xs font-bold text-emerald-700")
                            pdu.button(
                                "+",
                                on_click=make_inc_item_action(item_id),
                                class_name="!bg-white hover:!bg-emerald-100 !text-emerald-700 !font-bold !rounded-lg !px-2.5 !py-0.5",
                            )

                        txt(
                            f"₹{line_total}",
                            class_name="font-bold text-sm text-slate-900 w-16 text-right",
                        )

                # Tip your delivery partner
                pdu.divider()
                txt("🙏 Thank your delivery partner with a tip", class_name="text-sm font-semibold text-slate-800 block")
                current_tip = int(pdu.session_state.get("rider_tip", 0) or 0)
                with pdu.flex(direction="row", gap="sm", wrap=True):
                    for amt in (0, 20, 30, 50):
                        label = "No Tip" if amt == 0 else f"₹{amt}"
                        cls = (
                            "!bg-orange-500 !text-white !rounded-xl !px-4 !py-1.5 !text-xs !font-bold"
                            if current_tip == amt
                            else "!bg-slate-100 hover:!bg-orange-50 !text-slate-700 !rounded-xl !px-4 !py-1.5 !text-xs !font-medium"
                        )
                        pdu.button(label, on_click=make_tip_action(amt), class_name=cls)

        # Right Column (Coupons + Bill Summary + Place Order)
        with pdu.box(class_name="space-y-6"):
            # Coupons Card
            with pdu.box(class_name="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs space-y-3"):
                heading("🎟️ Apply Coupon", level=3, class_name="text-base font-bold text-slate-900")
                with pdu.form("coupon_form", border=False, class_name="!space-y-2"):
                    with pdu.flex(direction="row", gap="sm", align="center"):
                        pdu.text_input(
                            "",
                            value=pdu.session_state.get("manual_coupon", ""),
                            placeholder="Enter SWIGGYIT",
                            key="manual_coupon",
                            client=True,
                            class_name="flex-1 uppercase text-sm rounded-xl border-slate-200",
                        )
                        pdu.button(
                            "Apply",
                            on_click=action_apply_manual_coupon,
                            class_name="!bg-orange-500 hover:!bg-orange-600 !text-white !rounded-xl !px-4 !py-2 !text-xs !font-bold",
                        )

                with pdu.flex(direction="row", gap="xs", wrap=True):
                    for c in COUPONS:
                        code = str(c["code"])
                        is_applied = applied_coupon == code
                        cls = (
                            "!bg-emerald-600 !text-white !rounded-lg !px-2.5 !py-1 !text-xs !font-bold"
                            if is_applied
                            else "!bg-orange-50 hover:!bg-orange-100 !text-orange-700 !border !border-orange-200 !rounded-lg !px-2.5 !py-1 !text-xs !font-semibold"
                        )
                        pdu.button(code, on_click=make_apply_coupon_action(code), class_name=cls)

                if applied_coupon:
                    pdu.button(
                        f"Remove {applied_coupon} ✕",
                        on_click=action_remove_coupon,
                        class_name="!bg-transparent !text-rose-600 !text-xs !font-semibold !p-0",
                    )

                if pdu.session_state.get("coupon_feedback"):
                    txt(
                        str(pdu.session_state["coupon_feedback"]),
                        class_name="text-xs font-medium text-emerald-700 block",
                    )

            # Bill Summary Card
            with pdu.box(class_name="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-3"):
                heading("🧾 Bill Details", level=3, class_name="text-base font-bold text-slate-900")
                bill_rows = [
                    ("Item Total", f"₹{totals['item_total']}", "text-slate-600"),
                    (
                        "Delivery Fee",
                        "FREE" if totals["delivery_fee"] == 0 else f"₹{totals['delivery_fee']}",
                        "text-emerald-600 font-semibold" if totals["delivery_fee"] == 0 else "text-slate-600",
                    ),
                    ("Platform Fee", f"₹{totals['platform_fee']}", "text-slate-600"),
                    ("GST & Restaurant Charges", f"₹{totals['gst']}", "text-slate-600"),
                ]
                if totals["tip"] > 0:
                    bill_rows.append(("Delivery Partner Tip", f"₹{totals['tip']}", "text-slate-600"))
                if totals["discount"] > 0:
                    bill_rows.append((f"Coupon ({applied_coupon})", f"-₹{totals['discount']}", "text-emerald-600 font-semibold"))

                for label, val, val_cls in bill_rows:
                    with pdu.flex(direction="row", align="center", justify="between"):
                        txt(label, class_name="text-sm text-slate-600")
                        txt(val, class_name=f"text-sm {val_cls}")

                pdu.divider()

                with pdu.flex(direction="row", align="center", justify="between"):
                    txt("TO PAY", class_name="text-base font-extrabold text-slate-900")
                    txt(f"₹{totals['grand_total']}", class_name="text-lg font-extrabold text-slate-900")


@pdu.page("/cart", title="Cart & Checkout — Swiggy", public=True)
def cart_page():
    init_state()
    render_navbar(active_path="/cart")

    with pdu.box(class_name="max-w-6xl mx-auto px-4 md:px-6 pb-16 space-y-6"):
        cart_checkout_fragment()
        if get_cart():
            with pdu.box(class_name="max-w-md ml-auto"):
                pdu.button(
                    "Confirm & Place Order →",
                    on_click=action_place_order,
                    full_width=True,
                    hx_include="[name='delivery_address'],[name='delivery_landmark'],[name='delivery_note']",
                    class_name="!bg-emerald-600 hover:!bg-emerald-700 !text-white !font-extrabold !rounded-2xl !py-3.5 !text-base !shadow-lg",
                )
