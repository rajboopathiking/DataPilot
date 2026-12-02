import pydataui as pdu

from swiggy_clone.data import COUPONS, RESTAURANTS
from swiggy_clone.navbar import render_navbar
from swiggy_clone.state import (
    init_state,
    make_apply_coupon_action,
    make_open_restaurant_action,
)
from swiggy_clone.ui import heading, txt


@pdu.page("/offers", title="Offers & Coupons — Swiggy", public=True)
def offers_page():
    init_state()
    render_navbar(active_path="/offers")

    with pdu.box(class_name="max-w-7xl mx-auto px-4 md:px-6 pb-16 space-y-8"):
        with pdu.box(
            class_name="rounded-3xl bg-gradient-to-r from-amber-500 to-orange-600 p-8 text-white shadow-lg"
        ):
            heading("Best Offers & Promo Codes", level=1, class_name="text-white text-3xl font-extrabold")
            txt(
                "Apply exclusive Swiggy coupons directly to your cart or browse restaurants with deals.",
                class_name="text-orange-50 text-sm md:text-base mt-1 block",
            )

        with pdu.box(class_name="grid grid-cols-1 md:grid-cols-3 gap-6"):
            for coupon in COUPONS:
                code = str(coupon["code"])
                with pdu.box(
                    class_name="bg-white rounded-2xl border border-orange-200 p-6 shadow-sm space-y-3"
                ):
                    pdu.badge(f"CODE: {code}", color="orange", variant="solid")
                    heading(str(coupon["title"]), level=3, class_name="text-lg font-extrabold text-slate-900")
                    txt(str(coupon["subtitle"]), class_name="text-sm text-slate-500 block")
                    pdu.button(
                        f"Apply {code}",
                        on_click=make_apply_coupon_action(code, redirect_to_cart=True),
                        full_width=True,
                        class_name="!bg-orange-500 hover:!bg-orange-600 !text-white !font-bold !rounded-xl !py-2",
                    )

        heading("Restaurants with active deals", level=2, class_name="text-xl font-bold text-slate-900")
        with pdu.box(class_name="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6"):
            for rest in [r for r in RESTAURANTS if r.get("offer")]:
                with pdu.box(
                    class_name="bg-white rounded-2xl border border-slate-200 p-4 shadow-xs space-y-3"
                ):
                    pdu.image(
                        rest["image"],
                        alt=str(rest["name"]),
                        use_container_width=True,
                        height=144,
                        lazy=False,
                        class_name="w-full h-36 object-cover rounded-xl",
                    )
                    txt(str(rest["name"]), class_name="font-bold text-slate-900 block")
                    pdu.badge(str(rest["offer"]), color="orange", variant="subtle")
                    pdu.button(
                        "Order Now →",
                        on_click=make_open_restaurant_action(str(rest["id"])),
                        full_width=True,
                        class_name="!bg-slate-900 hover:!bg-slate-800 !text-white !font-semibold !rounded-xl !py-2 !text-xs",
                    )
