"""Commerce API router for PayFlow Intelligence - Phase 3: Cart & Checkout.

Handles cart management, offer optimization, and checkout order creation.
"""

import json

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.cart import CartService
from app.services.offer_optimization import apply_offers_to_cart

router = APIRouter(tags=["commerce"])


@router.get("/commerce/products")
async def list_products(db: Session = Depends(get_db)):
    """Return the product catalog (used by the commerce UI / API consumers)."""
    rows = db.execute(
        text(
            "SELECT id, name, category, brand, price, rating, attributes "
            "FROM products ORDER BY category, price"
        )
    ).fetchall()
    products = []
    for r in rows:
        attrs = r.attributes
        try:
            attrs = json.loads(attrs) if isinstance(attrs, str) else (attrs or {})
        except Exception:
            attrs = {}
        products.append(
            {
                "id": r.id,
                "name": r.name,
                "category": r.category,
                "brand": r.brand,
                "price": r.price,
                "rating": r.rating,
                "attributes": attrs,
            }
        )
    return products


@router.post("/cart/{customer_id}")
async def create_cart(
    customer_id: str,
    db: Session = Depends(get_db),
):
    """Create a new shopping cart for a customer."""
    from app.services.cart import CartService

    cart_service = CartService()
    cart_id = cart_service.create_cart(customer_id)

    # Get customer's typical budget from customers table
    cursor = db.execute(
        text("SELECT typical_budget FROM customers WHERE id = :cid"),
        {"cid": customer_id},
    )
    row = cursor.fetchone()
    budget = row[0] if row else 5000

    return {
        "cart_id": cart_id,
        "customer_id": customer_id,
        "budget": budget,
        "items": [],
        "totals": {"subtotal": 0, "discount": 0, "total": 0},
    }


@router.post("/cart/{cart_id}/items")
async def add_cart_item(
    cart_id: str,
    product_id: str,
    quantity: int = 1,
    db: Session = Depends(get_db),
):
    """Add a product to the cart."""
    cart_service = CartService()
    result = cart_service.add_item(cart_id, product_id, quantity)

    # Get full cart state
    cart = cart_service.get_cart(cart_id)

    return {
        "cart_id": cart_id,
        "item_added": True,
        "item": {
            "product_id": result["product_id"],
            "product_name": result["product_name"],
            "quantity": result["quantity"],
            "price": result["price"],
        },
        "totals": result["totals"],
        "items": cart["items"],
    }


@router.post("/cart/{cart_id}/items/remove")
async def remove_cart_item(
    cart_id: str,
    product_id: str,
    db: Session = Depends(get_db),
):
    """Remove a product from the cart."""
    cart_service = CartService()
    result = cart_service.remove_item(cart_id, product_id)

    # Get full cart state
    cart = cart_service.get_cart(cart_id)

    return {
        "cart_id": cart_id,
        "item_removed": result["removed"],
        "totals": cart["totals"],
        "items": cart["items"],
    }


@router.get("/cart/{identifier}")
async def get_cart(identifier: str, db: Session = Depends(get_db)):
    """Get the current state of a cart.

    Args:
        identifier: UUID of the cart, or customer_id to look up their active cart
    """
    cart_service = CartService()

    # Try first as a cart ID
    try:
        cart = cart_service.get_cart(identifier)
        return {
            "cart_id": cart["cart_id"],
            "items": cart["items"],
            "totals": cart["totals"],
        }
    except ValueError:
        # Fall back to looking up by customer_id
        cart = cart_service.get_cart_by_customer(identifier)
        return {
            "cart_id": cart["cart_id"],
            "items": cart["items"],
            "totals": cart["totals"],
        }


@router.post("/checkout")
async def checkout(
    payload: dict = Body(...),
    db: Session = Depends(get_db),
):
    """Checkout: create order and payment from cart.

    Expects JSON body: {"cart_id": "uuid", "payment_method": "credit_card"}

    Returns:
        Order creation response with order_id, payment_id, intent_snapshot
    """
    cart_id = payload.get("cart_id", "") if payload else ""
    payment_method = (
        payload.get("payment_method", "simulated") if payload else "simulated"
    )

    from app.services.cart import CartService

    cart_service = CartService()

    # Get cart state
    cart = cart_service.get_cart(cart_id)

    if not cart["items"]:
        raise HTTPException(status_code=400, detail="Cart is empty")

    # Get product details for each item
    import os
    import sqlite3 as sq

    db_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..", "payflow.db")
    )
    conn = sq.connect(db_path)
    cursor = conn.cursor()

    cart_items = []
    for item in cart["items"]:
        cursor.execute(
            "SELECT price, name, category FROM products WHERE id = ?",
            (item["product_id"],),
        )
        row = cursor.fetchone()
        if row:
            cart_items.append(
                {
                    "product_id": item["product_id"],
                    "name": row[1],
                    "price": row[0],
                    "quantity": item["quantity"],
                }
            )

    conn.close()

    # Apply offers (no active offers by default, but structure is ready)
    # In a full implementation, would extract intent-based offers here
    offers = []  # No offers applied by default

    offer_result = apply_offers_to_cart(cart_items, offers)

    # Calculate order totals
    subtotal = offer_result["total_subtotal"]
    discount = offer_result["total_discount"]
    total = offer_result["total_final"]

    # Create order
    import uuid as _uuid

    order_id = str(_uuid.uuid4())

    # Create order record in database
    db.execute(
        text("""
            INSERT INTO orders (id, customer_id, status, subtotal, discount_amount, total_amount, intent_snapshot, trace_id)
            VALUES (:id, :customer_id, 'pending', :subtotal, :discount, :total, :intent_snapshot, :trace_id)
        """),
        {
            "id": order_id,
            "customer_id": (
                cart["items"][0].get("customer_id", "unknown")
                if cart["items"]
                else "unknown"
            ),
            "subtotal": subtotal,
            "discount": discount,
            "total": total,
            "intent_snapshot": json.dumps(
                {}
            ),  # Would be populated from intent extraction
            "trace_id": str(_uuid.uuid4()),
        },
    )

    # Create initial payment record (simulated mode)
    payment_id = str(_uuid.uuid4())
    db.execute(
        text("""
            INSERT INTO payments (id, order_id, customer_id, amount, status, simulation_mode, trace_id)
            VALUES (:id, :order_id, :customer_id, :amount, 'pending', :simulation_mode, :trace_id)
        """),
        {
            "id": payment_id,
            "order_id": order_id,
            "customer_id": (
                cart["items"][0].get("customer_id", "unknown")
                if cart["items"]
                else "unknown"
            ),
            "amount": total,
            "simulation_mode": True,
            "trace_id": str(_uuid.uuid4()),
        },
    )

    db.commit()

    # Return order + payment info
    return {
        "order_id": order_id,
        "payment_id": payment_id,
        "customer_id": (
            cart["items"][0].get("customer_id", "unknown")
            if cart["items"]
            else "unknown"
        ),
        "subtotal": subtotal,
        "discount_amount": discount,
        "total_amount": total,
        "intent_snapshot": {},
        "payment_method": payment_method,
        "status": "pending_payment",
        "trace_id": "trace_will_be_set",
    }
