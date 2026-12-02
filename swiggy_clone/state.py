from datetime import datetime
from typing import Any, Dict, List
import uuid

import pydataui as pdu
from pydataui.state import _current_root_path

from swiggy_clone.data import CITIES, COUPONS, RESTAURANTS, get_restaurant_by_id


ORDER_STEPS: List[str] = [
    "Order Confirmed",
    "Preparing Food",
    "Out for Delivery",
    "Delivered",
]


def app_route(path: str) -> str:
    """Resolve route path safely for standalone or mounted deployments."""
    root = (_current_root_path.get() or "").rstrip("/")
    clean = "/" + path.lstrip("/")
    if clean == "/":
        return f"{root}/" if root else "/"
    return f"{root}{clean}"


def init_state() -> None:
    """Ensure server session state and Alpine client_state ($store.pdu) are seeded."""
    defaults = {
        "selected_city": CITIES[0],
        "search_query": "",
        "selected_category": "All",
        "filter_veg": False,
        "filter_rating": False,
        "filter_fast": False,
        "filter_offers": False,
        "sort_by": "Relevance",
        "selected_restaurant_id": RESTAURANTS[0]["id"],
        "menu_veg_only": False,
        "cart": {},
        "cart_restaurant_id": None,
        "applied_coupon": "",
        "manual_coupon": "",
        "coupon_feedback": "",
        "rider_tip": 0,
        "delivery_address": "42, 12th Main Road, HAL 2nd Stage, Indiranagar",
        "delivery_landmark": "Near Metro Station • Flat 302",
        "delivery_note": "Leave at door, ring bell once",
        "orders": [],
    }
    for k, v in defaults.items():
        if k not in pdu.session_state:
            pdu.session_state[k] = v

    pdu.client_state(
        {
            "selected_city": pdu.session_state["selected_city"],
            "search_query": pdu.session_state["search_query"],
            "selected_category": pdu.session_state["selected_category"],
            "filter_veg": bool(pdu.session_state["filter_veg"]),
            "filter_rating": bool(pdu.session_state["filter_rating"]),
            "filter_fast": bool(pdu.session_state["filter_fast"]),
            "filter_offers": bool(pdu.session_state["filter_offers"]),
            "sort_by": pdu.session_state["sort_by"],
            "menu_veg_only": bool(pdu.session_state["menu_veg_only"]),
            "delivery_address": pdu.session_state["delivery_address"],
            "delivery_landmark": pdu.session_state["delivery_landmark"],
            "delivery_note": pdu.session_state["delivery_note"],
            "manual_coupon": pdu.session_state["manual_coupon"],
        }
    )


# --------------------------------------------------
# Cart & Billing calculations
# --------------------------------------------------

def get_cart() -> Dict[str, Dict[str, Any]]:
    return pdu.session_state.get("cart", {})


def get_cart_count() -> int:
    return sum(int(entry.get("qty", 0)) for entry in get_cart().values())


def get_cart_totals() -> Dict[str, Any]:
    cart = get_cart()
    item_total = sum(int(e["price"]) * int(e["qty"]) for e in cart.values())
    if item_total == 0:
        return {
            "item_total": 0,
            "delivery_fee": 0,
            "platform_fee": 0,
            "gst": 0,
            "discount": 0,
            "tip": 0,
            "grand_total": 0,
        }

    delivery_fee = 0 if item_total >= 499 else 35
    platform_fee = 6
    gst = round(item_total * 0.05)
    tip = int(pdu.session_state.get("rider_tip", 0) or 0)

    discount = 0
    coupon_code = (pdu.session_state.get("applied_coupon") or "").strip().upper()
    for coupon in COUPONS:
        if coupon["code"] == coupon_code and item_total >= int(coupon["min_order"]):
            if coupon["type"] == "flat":
                discount = int(coupon["value"])
            elif coupon["type"] == "percent":
                discount = min(
                    round(item_total * int(coupon["value"]) / 100),
                    int(coupon["max_discount"]),
                )
            elif coupon["type"] == "free_delivery":
                discount = delivery_fee
            break

    grand_total = max(0, item_total + delivery_fee + platform_fee + gst + tip - discount)
    return {
        "item_total": item_total,
        "delivery_fee": delivery_fee,
        "platform_fee": platform_fee,
        "gst": gst,
        "discount": discount,
        "tip": tip,
        "grand_total": grand_total,
    }


# --------------------------------------------------
# Action callbacks (Fragment-friendly, no full reload)
# --------------------------------------------------

def action_search():
    return pdu.switch_page(app_route("/"))


def action_save_address():
    # Values synced automatically into session_state from form submit; fragment re-renders.
    return None


def make_open_restaurant_action(restaurant_id: str):
    def _open():
        pdu.session_state["selected_restaurant_id"] = restaurant_id
        pdu.session_state["menu_veg_only"] = False
        return pdu.switch_page(app_route("/menu"))
    return _open


def make_add_item_action(restaurant_id: str, item: Dict[str, Any]):
    def _add():
        cart = dict(get_cart())
        current_rest = pdu.session_state.get("cart_restaurant_id")
        if current_rest and current_rest != restaurant_id and cart:
            cart = {}
            pdu.session_state["applied_coupon"] = ""
            pdu.session_state["coupon_feedback"] = ""

        item_id = str(item["id"])
        existing = cart.get(item_id)
        if existing:
            existing["qty"] = int(existing["qty"]) + 1
        else:
            cart[item_id] = {
                "id": item_id,
                "name": item["name"],
                "price": int(item["price"]),
                "is_veg": bool(item["is_veg"]),
                "restaurant_id": restaurant_id,
                "qty": 1,
            }
        pdu.session_state["cart"] = cart
        pdu.session_state["cart_restaurant_id"] = restaurant_id
        # Returns None so @pdu.fragment swaps only the fragment DOM without full-page reload
    return _add


def make_dec_item_action(item_id: str):
    def _dec():
        cart = dict(get_cart())
        if item_id in cart:
            new_qty = int(cart[item_id]["qty"]) - 1
            if new_qty <= 0:
                cart.pop(item_id, None)
            else:
                cart[item_id]["qty"] = new_qty
        pdu.session_state["cart"] = cart
        if not cart:
            pdu.session_state["cart_restaurant_id"] = None
            pdu.session_state["applied_coupon"] = ""
            pdu.session_state["coupon_feedback"] = ""
            return pdu.rerun()
    return _dec


def make_inc_item_action(item_id: str):
    def _inc():
        cart = dict(get_cart())
        if item_id in cart:
            cart[item_id]["qty"] = int(cart[item_id]["qty"]) + 1
        pdu.session_state["cart"] = cart
    return _inc


def action_clear_cart():
    pdu.session_state["cart"] = {}
    pdu.session_state["cart_restaurant_id"] = None
    pdu.session_state["applied_coupon"] = ""
    pdu.session_state["coupon_feedback"] = ""
    return pdu.rerun()


def make_tip_action(amount: int):
    def _tip():
        pdu.session_state["rider_tip"] = amount
    return _tip


def apply_coupon_code(code: str) -> None:
    clean = code.strip().upper()
    totals = get_cart_totals()
    item_total = totals["item_total"]
    if not clean:
        pdu.session_state["applied_coupon"] = ""
        pdu.session_state["coupon_feedback"] = "Enter a coupon code."
        return

    match = next((c for c in COUPONS if c["code"] == clean), None)
    if not match:
        pdu.session_state["coupon_feedback"] = f"Invalid coupon '{clean}'. Try SWIGGYIT, WELCOME50, or FREEDEL."
        return

    if item_total < int(match["min_order"]):
        pdu.session_state["coupon_feedback"] = (
            f"{clean} requires a minimum order of ₹{match['min_order']}."
        )
        return

    pdu.session_state["applied_coupon"] = clean
    pdu.session_state["coupon_feedback"] = f"Coupon {clean} applied! You saved on this order."


def make_apply_coupon_action(code: str, redirect_to_cart: bool = False):
    def _apply():
        apply_coupon_code(code)
        if redirect_to_cart and get_cart():
            return pdu.switch_page(app_route("/cart"))
        if redirect_to_cart:
            return pdu.rerun()
        return None
    return _apply


def action_apply_manual_coupon():
    code = pdu.session_state.get("manual_coupon") or ""
    apply_coupon_code(code)


def action_remove_coupon():
    pdu.session_state["applied_coupon"] = ""
    pdu.session_state["coupon_feedback"] = "Coupon removed."


def action_place_order():
    cart = get_cart()
    if not cart:
        return None

    totals = get_cart_totals()
    rest = get_restaurant_by_id(pdu.session_state.get("cart_restaurant_id") or "")
    orders = list(pdu.session_state.get("orders", []))
    orders.insert(
        0,
        {
            "order_id": f"SWG-{str(uuid.uuid4())[:6].upper()}",
            "restaurant_name": rest["name"] if rest else "Swiggy Partner",
            "area": rest["area"] if rest else "",
            "items": list(cart.values()),
            "total": totals["grand_total"],
            "address": pdu.session_state.get("delivery_address", ""),
            "landmark": pdu.session_state.get("delivery_landmark", ""),
            "placed_at": datetime.now().strftime("%d %b %Y, %I:%M %p"),
            "step_index": 0,
        },
    )
    pdu.session_state["orders"] = orders
    pdu.session_state["cart"] = {}
    pdu.session_state["cart_restaurant_id"] = None
    pdu.session_state["applied_coupon"] = ""
    pdu.session_state["coupon_feedback"] = ""
    return pdu.switch_page(app_route("/orders"))


def make_advance_order_action(order_id: str):
    def _advance():
        orders = list(pdu.session_state.get("orders", []))
        for o in orders:
            if o["order_id"] == order_id and o["step_index"] < len(ORDER_STEPS) - 1:
                o["step_index"] += 1
        pdu.session_state["orders"] = orders
    return _advance
