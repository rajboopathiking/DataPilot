import pydataui as pdu

from swiggy_clone.navbar import render_navbar
from swiggy_clone.state import (
    ORDER_STEPS,
    app_route,
    init_state,
    make_advance_order_action,
)
from swiggy_clone.ui import heading, txt


@pdu.fragment
def orders_list_fragment():
    """Partial HTMX fragment for live order status updates."""
    orders = pdu.session_state.get("orders", [])

    if not orders:
        with pdu.box(
            class_name="bg-white rounded-3xl border border-slate-200 p-12 text-center space-y-4 shadow-sm"
        ):
            heading("No orders placed yet", level=3, class_name="text-lg font-bold text-slate-800")
            txt(
                "Place an order from any restaurant to track preparation and delivery live.",
                class_name="text-sm text-slate-500 block",
            )
            pdu.link_button(
                "Order Now →",
                url=app_route("/"),
                new_tab=False,
                class_name="!bg-orange-500 hover:!bg-orange-600 !text-white !font-bold !rounded-xl !px-6 !py-3",
            )
        return

    with pdu.box(class_name="space-y-6"):
        for order in orders:
            step_idx = int(order.get("step_index", 0))
            is_delivered = step_idx >= len(ORDER_STEPS) - 1

            with pdu.box(
                class_name="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-5"
            ):
                with pdu.flex(direction="row", align="start", justify="between", wrap=True, gap="md"):
                    with pdu.box(class_name="space-y-1"):
                        with pdu.flex(direction="row", align="center", gap="sm"):
                            txt(
                                str(order["restaurant_name"]),
                                class_name="text-lg font-extrabold text-slate-900",
                            )
                            pdu.badge(
                                ORDER_STEPS[step_idx],
                                color="emerald" if is_delivered else "orange",
                                variant="subtle",
                            )
                        txt(
                            f"Order #{order['order_id']} • Placed on {order['placed_at']}",
                            class_name="text-xs text-slate-500 block",
                        )
                        if order.get("address"):
                            txt(
                                f"📍 {order['address']} ({order.get('landmark', '')})",
                                class_name="text-xs text-slate-400 block",
                            )

                    txt(
                        f"Paid ₹{order['total']}",
                        class_name="text-base font-extrabold text-slate-900",
                    )

                with pdu.box(class_name="grid grid-cols-2 md:grid-cols-4 gap-3"):
                    for idx, step_name in enumerate(ORDER_STEPS):
                        done = idx <= step_idx
                        box_cls = (
                            "rounded-2xl p-3 border text-center bg-emerald-50 border-emerald-300"
                            if done
                            else "rounded-2xl p-3 border text-center bg-slate-50 border-slate-200"
                        )
                        txt_cls = (
                            "text-xs font-bold text-emerald-700 block"
                            if done
                            else "text-xs font-medium text-slate-400 block"
                        )
                        icon = "✅" if done else "⏳"
                        with pdu.box(class_name=box_cls):
                            txt(icon, class_name="text-base block")
                            txt(step_name, class_name=txt_cls)

                items_summary = ", ".join(f"{i['qty']}x {i['name']}" for i in order["items"])
                with pdu.flex(direction="row", align="center", justify="between", wrap=True, gap="md"):
                    txt(
                        f"Items: {items_summary}",
                        class_name="text-sm text-slate-600",
                    )
                    if not is_delivered:
                        pdu.button(
                            "Update Tracking Step →",
                            on_click=make_advance_order_action(str(order["order_id"])),
                            class_name="!bg-orange-500 hover:!bg-orange-600 !text-white !font-semibold !rounded-xl !px-4 !py-2 !text-xs",
                        )


@pdu.page("/orders", title="Orders & Tracking — Swiggy", public=True)
def orders_page():
    init_state()
    render_navbar(active_path="/orders")

    with pdu.box(class_name="max-w-5xl mx-auto px-4 md:px-6 pb-16 space-y-6"):
        heading("Your Orders", level=1, class_name="text-2xl font-extrabold text-slate-900")
        orders_list_fragment()
