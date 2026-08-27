"""Offer Optimization Service for PayFlow Intelligence.

Deterministic offer calculations per TRD Section 4.4.
All prices in paise (integer). No LLM involvement in calculations.
"""

from typing import Any

# Offer type constants
OFFER_PERCENTAGE = "percentage"
OFFER_FIXED = "fixed"
OFFER_CASHBACK = "cashback"
OFFER_FREE_SHIPPING = "free_shipping"
OFFER_LOYALTY = "loyalty"


def calculate_offer(
    effective_price: int,
    offer_type: str,
    offer_value: float,
    conditions: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Calculate the effective price and breakdown for a given offer.

    Calculation order per TRD: percentage first, fixed second, cashback third,
    free shipping applied to shipping component, loyalty applied last.

    Args:
        effective_price: Base price in paise (before offer)
        offer_type: One of OFFER_PERCENTAGE, OFFER_FIXED, OFFER_CASHBACK,
                    OFFER_FREE_SHIPPING, OFFER_LOYALTY
        offer_value: Offer value (percentage rate, fixed amount, etc.)
        conditions: Optional conditions dict (min_order, customer_tier, etc.)

    Returns:
        Dict with effective_price, discount_breakdown, applicable_offers
    """
    discount_breakdown = {}
    applicable_offers: list[dict[str, Any]] = []

    # Work on a copy
    current_price = effective_price

    # 1. Percentage discount (applied first)
    if offer_type == OFFER_PERCENTAGE or (
        conditions and conditions.get("type") == OFFER_PERCENTAGE
    ):
        percentage = (
            offer_value if isinstance(offer_value, float) else float(offer_value)
        )
        discount_amount = int(current_price * percentage / 100)
        discounted_price = current_price - discount_amount
        discount_breakdown["percentage"] = {
            "percentage": round(percentage, 2),
            "discount_amount": discount_amount,
            "discounted_price": discounted_price,
        }
        current_price = discounted_price
        applicable_offers.append(
            {
                "type": OFFER_PERCENTAGE,
                "value": percentage,
                "effective_price": current_price,
            }
        )

    # 2. Fixed discount (applied second)
    if offer_type == OFFER_FIXED or (
        conditions and conditions.get("type") == OFFER_FIXED
    ):
        fixed_amount = offer_value if isinstance(offer_value, int) else int(offer_value)
        discount_amount = min(fixed_amount, current_price)  # Price can't go below 0
        discounted_price = current_price - discount_amount
        discount_breakdown["fixed"] = {
            "fixed_amount": fixed_amount,
            "discount_amount": discount_amount,
            "discounted_price": discounted_price,
        }
        current_price = discounted_price
        applicable_offers.append(
            {
                "type": OFFER_FIXED,
                "value": fixed_amount,
                "effective_price": current_price,
            }
        )

    # 3. Cashback (applied third)
    if offer_type == OFFER_CASHBACK or (
        conditions and conditions.get("type") == OFFER_CASHBACK
    ):
        cashback_amount = (
            offer_value if isinstance(offer_value, int) else int(offer_value)
        )
        # Cashback doesn't change effective_price, just displays as refund after payment
        discount_breakdown["cashback"] = {
            "cashback_amount": cashback_amount,
            "display": (
                f"â‚¢ ₹{cashback_amount // 100}" if cashback_amount else "No cashback"
            ),
        }
        applicable_offers.append(
            {
                "type": OFFER_CASHBACK,
                "value": cashback_amount,
                "effective_price": current_price,
            }
        )

    # 4. Free shipping (applied to shipping component)
    if offer_type == OFFER_FREE_SHIPPING or (
        conditions and conditions.get("type") == OFFER_FREE_SHIPPING
    ):
        discount_breakdown["free_shipping"] = {
            "shipping_savings": effective_price,  # Full price saved on shipping
            "effective_shipping": 0,
        }
        applicable_offers.append(
            {
                "type": OFFER_FREE_SHIPPING,
                "value": True,
                "effective_price": current_price,
            }
        )

    # 5. Loyalty discount (applied last)
    if offer_type == OFFER_LOYALTY or (
        conditions and conditions.get("type") == OFFER_LOYALTY
    ):
        loyalty_rate = (
            offer_value if isinstance(offer_value, float) else offer_value / 100.0
        )
        loyalty_discount = int(current_price * loyalty_rate / 100)
        discounted_price = current_price - loyalty_discount
        discount_breakdown["loyalty"] = {
            "loyalty_rate": round(loyalty_rate, 4),
            "loyalty_discount": loyalty_discount,
            "discounted_price": discounted_price,
        }
        current_price = discounted_price
        applicable_offers.append(
            {
                "type": OFFER_LOYALTY,
                "value": loyalty_rate,
                "effective_price": current_price,
            }
        )

    # Final effective price
    final_price = max(current_price, 0)  # Ensure no negative prices

    discount_breakdown["final"] = {
        "original_price": effective_price,
        "final_price": final_price,
        "total_discount": effective_price - final_price,
    }

    return {
        "effective_price": final_price,
        "discount_breakdown": discount_breakdown,
        "applicable_offers": applicable_offers,
    }


def apply_offers_to_cart(
    cart_items: list[dict[str, Any]], offers: list[dict[str, Any]]
) -> dict[str, Any]:
    """Apply multiple offers to cart items and calculate final totals.

    Args:
        cart_items: List of cart item dicts with 'price' and 'product_id'
        offers: List of offer dicts with 'type', 'value', 'conditions'

    Returns:
        Dict with breakdown per item and overall totals
    """
    total_subtotal = 0
    total_discount = 0
    total_final = 0
    item_breakdowns = []

    for item in cart_items:
        price = item.get("price", 0)
        item_offers = [
            o for o in offers if o.get("product_id") == item.get("product_id") or True
        ]

        # Default: no offers applied, use base price
        if not item_offers:
            item_offers = [{"type": "none", "value": 0}]

        item_result = calculate_offer(
            price,
            item_offers[0].get("type", "none"),
            item_offers[0].get("value", 0),
            item_offers[0].get("conditions"),
        )

        item_subtotal = price
        item_discount = (
            item_result["discount_breakdown"].get("final", {}).get("total_discount", 0)
        )
        item_final = item_result["effective_price"]

        total_subtotal += item_subtotal
        total_discount += item_discount
        total_final += item_final

        item_breakdowns.append(
            {
                "product_id": item.get("product_id"),
                "product_name": item.get("name", "Unknown"),
                "quantity": item.get("quantity", 1),
                "original_price": item_subtotal,
                "final_price": item_final,
                "discount": item_discount,
                "breakdown": item_result["discount_breakdown"],
                "applicable_offers": item_result["applicable_offers"],
            }
        )

    return {
        "item_breakdowns": item_breakdowns,
        "total_subtotal": total_subtotal,
        "total_discount": total_discount,
        "total_final": total_final,
    }
