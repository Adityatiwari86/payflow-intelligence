"""AI Intent Extraction Service for PayFlow Intelligence.

Extracts structured requirements from natural language customer queries.

Rule: the service MUST NOT invent values. A field is only present in the
returned intent when the user's query actually implies it. Fields that are
not mentioned are simply omitted (never defaulted to "medium"/"no"/etc.).
"""

import re
from typing import Any


# ──────────────────────────────────────────────────────────────────────
# Intent Extraction
# ──────────────────────────────────────────────────────────────────────
def extract_intent(text: str, customer_id: str | None = None) -> dict[str, Any]:
    """Extract structured intent from a natural language query.

    Returns a dict containing ONLY the fields the query actually implies.
    Possible keys: category, budget, gaming, office_calls, microphone,
    wireless, battery, brand_preference.

    No field is ever defaulted to a placeholder value.
    """
    text_lower = text.lower()
    intent: dict[str, Any] = {}

    # ── Category ───────────────────────────────────────────────────────
    category_keywords = {
        "headphones": ["headphone", "headset", "earphone", "earbuds", "buds"],
        "speakers": ["speaker", "bluetooth speaker"],
        "keyboards": ["keyboard", "mechanical keyboard"],
        "mice": ["mouse", "gaming mouse"],
        "monitors": ["monitor", "display"],
        "laptops": ["laptop", "notebook"],
    }
    for cat, keywords in category_keywords.items():
        if any(kw in text_lower for kw in keywords):
            intent["category"] = cat
            break

    # ── Budget ─────────────────────────────────────────────────────────
    budget_patterns = [
        r"under\s+₹?\s*(\d+(?:,\d*)?)",
        r"below\s+₹?\s*(\d+(?:,\d*)?)",
        r"less than\s+₹?\s*(\d+(?:,\d*)?)",
        r"max\s+₹?\s*(\d+(?:,\d*)?)",
        r"budget\s+(?:of\s+)?₹?\s*(\d+(?:,\d*)?)",
        r"₹?\s*(\d+(?:,\d*)?)\s*rupees?",
    ]
    for pattern in budget_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            budget_str = match.group(1).replace(",", "")
            try:
                intent["budget"] = int(budget_str)
            except ValueError:
                pass
            break

    # ── Feature presence (only when explicitly mentioned) ──────────────
    feature_keywords = {
        "gaming": ["gaming", "game", "fps", "esports", "pro gaming"],
        "office_calls": ["office", "call", "work", "professional", "teams", "zoom", "meeting"],
        "microphone": ["microphone", "mic", "call quality"],
    }
    for feature, keywords in feature_keywords.items():
        if any(kw in text_lower for kw in keywords):
            intent[feature] = "high"

    # ── Wireless (only when mentioned) ─────────────────────────────────
    if any(kw in text_lower for kw in ["wireless", "bluetooth", "no wire", "no wires"]):
        intent["wireless"] = "yes"

    # ── Battery life (only when mentioned) ─────────────────────────────
    battery_patterns = [
        r"battery\s+(?:life|backup)\s+(?:is\s+)?(?:up to\s+)?(\d+)\s*(?:hours?|hrs?)",
        r"(\d+)\s*(?:hours?|hrs?)\s+battery",
        r"long.?battery",
        r"battery\s+(?:is\s+)?(?:more|most)\s+important",
    ]
    for pattern in battery_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            intent["battery"] = "very_high"
            break

    # ── Brand preference (only when mentioned) ─────────────────────────
    brands = [
        "boat", "boAt", "sony", "sennheiser", "bose", "jbl",
        "audio-technica", "apple", "samsung", "logitech", "razer",
    ]
    for brand in brands:
        if brand.lower() in text_lower:
            intent["brand_preference"] = brand
            break

    if customer_id:
        intent["customer_id"] = customer_id

    return intent
