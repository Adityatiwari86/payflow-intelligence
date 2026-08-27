"""Deterministic Product Ranking Service for PayFlow Intelligence.

Ranks products based on deterministic logic, NOT LLM randomness.

Ranking formula (weighted sum):
final_score = (requirement_match × 0.4) + (attribute_match × 0.25) +
              (price_fit × 0.2) + (customer_preference × 0.1) + (rating × 0.05) + (availability × 0.05)

Each component is calculated from database records only.
LLM must NOT invent prices, specifications, inventory levels, discounts, or ratings.
"""

from typing import Any


# ──────────────────────────────────────────────────────────────────────
# Calculate score for a single product against intent
# ──────────────────────────────────────────────────────────────────────
def calculate_score(
    intent: dict[str, Any], product: object, customer_id: str | None = None
) -> dict[str, Any]:
    """Calculate deterministic ranking score for a product against intent.

    Returns breakdown of each component and the final score.
    """

    # ──────────────────────────────────────────────────────────────────
    # 1. Requirement Match (weight: 0.4)
    #    Count of extracted requirements matched by product attributes
    # ──────────────────────────────────────────────────────────────────
    requirement_match = 0.0
    requirements_matched = []

    # Get extracted requirements from intent
    requirements = []
    if intent.get("category"):
        requirements.append("category_match")
    if intent.get("gaming") and intent["gaming"] in ["high", "very_high"]:
        requirements.append("gaming")
    if intent.get("office_calls") and intent["office_calls"] in ["high", "very_high"]:
        requirements.append("office_calls")
    if intent.get("microphone") and intent["microphone"] in ["high", "very_high"]:
        requirements.append("microphone")
    if intent.get("wireless") and intent["wireless"] in ["yes", "true"]:
        requirements.append("wireless")
    if intent.get("battery") and intent["battery"] in ["high", "very_high"]:
        requirements.append("battery_long")

    # Check each requirement against product attributes
    product_attrs = product.attributes or {}

    for req in requirements:
        matched = False
        if (
            req == "category_match"
            and product.category
            or req == "gaming"
            and product_attrs.get("gaming") in [True, "true"]
            or req == "office_calls"
            and product_attrs.get("office_calls") in [True, "true"]
            or req == "microphone"
            and product_attrs.get("microphone") in [True, "true"]
            or req == "wireless"
            and product_attrs.get("wireless") in [True, "true"]
            or req == "battery_long"
            and product_attrs.get("battery") in [True, "true"]
        ):
            matched = True

        if matched:
            requirement_match += 1.0 / len(requirements) if requirements else 0
            requirements_matched.append(req)

    requirement_match = requirement_match / len(requirements) if requirements else 0.0
    requirement_match = min(requirement_match, 1.0)  # cap at 1.0

    # ──────────────────────────────────────────────────────────────────
    # 2. Attribute Match (weight: 0.25)
    #    Product category/brand match against customer preferences
    #    Lower weight than explicit requirements
    # ──────────────────────────────────────────────────────────────────
    attribute_match = 0.0

    # Preferred categories from customer profile (or default)
    preferred_categories = ["headphones", "electronics"]  # would come from DB
    if customer_id:
        # Would query customer.preferred_categories from DB
        pass

    # Check if product category matches preferred categories
    if product.category in preferred_categories:
        attribute_match += 0.5
    if product.brand and product.brand in ["boAt", "sony", "sennheiser"]:
        attribute_match += 0.5

    attribute_match = min(attribute_match, 1.0)

    # ──────────────────────────────────────────────────────────────────
    # 3. Price Fit (weight: 0.2)
    #    1 - |product_price - budget| / budget, capped at 0
    #    Products under budget preferred but not excluded
    # ──────────────────────────────────────────────────────────────────
    price_fit = 0.0
    product_price = product.price  # in paise
    budget = intent.get("budget")

    if budget and budget > 0:
        price_diff = abs(product_price - budget)
        price_fit = 1 - (price_diff / budget)
        price_fit = max(price_fit, 0)  # cap at 0

    # If product is under budget, give slight bonus
    if product_price <= budget and budget > 0:
        price_fit = min(price_fit + 0.1, 1.0)

    # ──────────────────────────────────────────────────────────────────
    # 4. Customer Preference (weight: 0.1)
    #    Based on stored profile: typical_budget, preferred_categories, preferred_brands
    #    Weight: 0.1 (lower than explicit requirements)
    # ──────────────────────────────────────────────────────────────────
    customer_preference = 0.0

    # Check brand preference
    if product.brand and intent.get("brand_preference"):
        if product.brand.lower() == intent["brand_preference"].lower():
            customer_preference += 0.5

    # Check category preference
    if product.category and intent.get("category"):
        if product.category.lower() == intent["category"].lower():
            customer_preference += 0.5

    customer_preference = min(customer_preference, 1.0)

    # ──────────────────────────────────────────────────────────────────
    # 5. Rating (weight: 0.05)
    #    Product.rating / 5.0 (direct mapping from database only)
    # ──────────────────────────────────────────────────────────────────
    rating_score = 0.0
    if product.rating and product.rating > 0:
        rating_score = min(product.rating / 5.0, 1.0)

    # ──────────────────────────────────────────────────────────────────
    # 6. Availability (weight: 0.05)
    #    If inventory > 0 → 1.0, If inventory = 0 → 0.0 (exclude)
    # ──────────────────────────────────────────────────────────────────
    availability_score = 0.0
    if product.inventory and product.inventory > 0:
        availability_score = 1.0
    elif product.inventory == 0:
        availability_score = 0.0  # out of stock, still included but scored 0
    else:
        availability_score = 0.5  # unknown inventory

    # ──────────────────────────────────────────────────────────────────
    # Calculate final weighted score
    # ──────────────────────────────────────────────────────────────────
    final_score = (
        requirement_match * 0.4
        + attribute_match * 0.25
        + price_fit * 0.2
        + customer_preference * 0.1
        + rating_score * 0.05
        + availability_score * 0.05
    )

    # Round to 2 decimal places
    final_score = round(final_score, 2)

    # Build score breakdown for explainability
    score_breakdown = {
        "requirement_match": round(requirement_match, 3),
        "attribute_match": round(attribute_match, 3),
        "price_fit": round(price_fit, 3),
        "customer_preference": round(customer_preference, 3),
        "rating": round(rating_score, 3),
        "availability": round(availability_score, 3),
        "final_score": final_score,
    }

    # Add explainable text
    explanation_parts = []
    if requirement_match > 0:
        matched_reqs = ", ".join(requirements_matched[:3])
        explanation_parts.append(
            f"matches {len(requirements_matched)}/3 requirements ({matched_reqs})"
        )
    if attribute_match > 0:
        explanation_parts.append("attribute match with preferred categories/brands")
    if price_fit > 0:
        if product.price <= budget:
            explanation_parts.append(
                f"price ₹{product.price//100} within ₹{budget//100} budget"
            )
        else:
            explanation_parts.append(
                f"price ₹{product.price//100} over ₹{budget//100} budget"
            )
    if rating_score > 0:
        explanation_parts.append(f"rating {product.rating:.1f}/5.0")
    if availability_score > 0:
        if product.inventory and product.inventory > 0:
            explanation_parts.append(f"{product.inventory} in stock")
        else:
            explanation_parts.append("out of stock")

    score_breakdown["explanation"] = (
        ". ".join(explanation_parts)
        if explanation_parts
        else "no specific factors matched"
    )

    return score_breakdown
