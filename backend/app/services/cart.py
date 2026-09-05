"""Cart Service for PayFlow Intelligence.

Handles shopping cart creation, item management, and totals calculation.
Cart persists in SQLite database (no Redis required for MVP).
"""

import os
import sqlite3
import uuid
from typing import Any

DEFAULT_DB_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "payflow.db")
)


class CartService:
    """Shopping cart service backed by SQLite."""

    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self.db_path = db_path
        self._init_schema()

    def _get_connection(self):
        """Get a SQLite connection with row factory."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self):
        """Initialize cart tables if they don't exist."""
        conn = self._get_connection()
        cursor = conn.cursor()

        # Create carts table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS carts (
                id TEXT PRIMARY KEY,
                customer_id TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now')),
                updated_at TEXT DEFAULT (datetime('now'))
            )
        """)

        # Create cart_items table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cart_items (
                id TEXT PRIMARY KEY,
                cart_id TEXT NOT NULL,
                product_id TEXT NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 1,
                price_at_add INTEGER NOT NULL,  -- price in paise at time of adding
                FOREIGN KEY (cart_id) REFERENCES carts(id),
                FOREIGN KEY (product_id) REFERENCES products(id)
            )
        """)

        # Create indexes
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_cart_items_cart_id ON cart_items(cart_id)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_cart_items_product_id ON cart_items(product_id)"
        )

        conn.commit()
        conn.close()

    def __enter__(self):
        self._init_schema()
        return self

    def __exit__(self, *args):
        pass

    def create_cart(self, customer_id: str) -> str:
        """Create a new cart for a customer.

        Args:
            customer_id: UUID of the customer

        Returns:
            UUID of the created cart
        """
        cart_id = str(uuid.uuid4())
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO carts (id, customer_id) VALUES (?, ?)",
            (cart_id, customer_id),
        )
        conn.commit()
        conn.close()
        return cart_id

    def add_item(
        self, cart_id: str, product_id: str, quantity: int = 1
    ) -> dict[str, Any]:
        """Add a product to the cart.

        Args:
            cart_id: UUID of the cart
            product_id: UUID of the product
            quantity: number of units to add

        Returns:
            Dict with cart update details including new totals
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        # Get product price
        cursor.execute(
            "SELECT price, name, category FROM products WHERE id = ?", (product_id,)
        )
        product = cursor.fetchone()
        if not product:
            conn.close()
            raise ValueError(f"Product {product_id} not found")

        price = product["price"]
        name = product["name"]

        # Add or update cart item
        cursor.execute(
            "SELECT id FROM cart_items WHERE cart_id = ? AND product_id = ?",
            (cart_id, product_id),
        )
        existing = cursor.fetchone()
        if existing:
            cursor.execute(
                "UPDATE cart_items SET quantity = quantity + ?, price_at_add = ? WHERE id = ?",
                (quantity, price, existing["id"]),
            )
        else:
            cursor.execute(
                "INSERT INTO cart_items (id, cart_id, product_id, quantity, price_at_add) VALUES (?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), cart_id, product_id, quantity, price),
            )

        # Update cart timestamp
        cursor.execute(
            "UPDATE carts SET updated_at = datetime('now') WHERE id = ?", (cart_id,)
        )

        # Calculate cart totals
        totals = self._calculate_cart_totals(conn, cart_id)

        conn.commit()
        conn.close()

        return {
            "cart_id": cart_id,
            "product_id": product_id,
            "product_name": name,
            "quantity": quantity,
            "price": price,
            "totals": totals,
        }

    def remove_item(self, cart_id: str, product_id: str) -> dict[str, Any]:
        """Remove a product from the cart.

        Args:
            cart_id: UUID of the cart
            product_id: UUID of the product to remove

        Returns:
            Dict with cart update details including new totals
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        # Check if item exists
        cursor.execute(
            "SELECT quantity, price_at_add FROM cart_items WHERE cart_id = ? AND product_id = ?",
            (cart_id, product_id),
        )
        item = cursor.fetchone()
        if not item:
            conn.close()
            raise ValueError(f"Product {product_id} not found in cart {cart_id}")

        # Remove the item
        cursor.execute(
            "DELETE FROM cart_items WHERE cart_id = ? AND product_id = ?",
            (cart_id, product_id),
        )

        # Calculate cart totals (after removal)
        totals = self._calculate_cart_totals(conn, cart_id)

        # If cart is empty, optionally delete it
        cursor.execute(
            "SELECT COUNT(*) as cnt FROM cart_items WHERE cart_id = ?", (cart_id,)
        )
        count = cursor.fetchone()["cnt"]
        if count == 0:
            cursor.execute("DELETE FROM carts WHERE id = ?", (cart_id,))

        conn.commit()
        conn.close()

        return {
            "cart_id": cart_id,
            "product_id": product_id,
            "removed": True,
            "totals": totals,
        }

    def get_cart(self, cart_id: str) -> dict[str, Any]:
        """Get the current state of a cart.

        Args:
            cart_id: UUID of the cart

        Returns:
            Dict with cart items and totals
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        # Check cart exists
        cursor.execute("SELECT customer_id FROM carts WHERE id = ?", (cart_id,))
        cart = cursor.fetchone()
        if not cart:
            conn.close()
            raise ValueError(f"Cart {cart_id} not found")

        # Get all items
        cursor.execute(
            """
            SELECT product_id, quantity, price_at_add
            FROM cart_items
            WHERE cart_id = ?
        """,
            (cart_id,),
        )
        items = cursor.fetchall()

        # Build items list
        item_details = []
        for item in items:
            cursor.execute(
                "SELECT name, category, price FROM products WHERE id = ?",
                (item["product_id"],),
            )
            product = cursor.fetchone()
            item_details.append(
                {
                    "product_id": item["product_id"],
                    "product_name": product["name"],
                    "category": product["category"],
                    "quantity": item["quantity"],
                    "price": item["price_at_add"],
                    "subtotal": item["quantity"] * item["price_at_add"],
                }
            )

        # Calculate totals
        totals = self._calculate_cart_totals(conn, cart_id, item_details)

        conn.close()

        return {
            "cart_id": cart_id,
            "customer_id": cart["customer_id"],
            "items": item_details,
            "totals": totals,
        }

    def get_cart_by_customer(self, customer_id: str) -> dict[str, Any]:
        """Get the active cart for a customer.

        If the customer has no cart, creates one and returns it.

        Args:
            customer_id: UUID of the customer

        Returns:
            Dict with cart items and totals
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        # Check if customer already has a cart
        cursor.execute(
            "SELECT id FROM carts WHERE customer_id = ? ORDER BY created_at DESC LIMIT 1",
            (customer_id,),
        )
        row = cursor.fetchone()
        if row:
            cart_id = row["id"]
            # Get all items
            cursor.execute(
                """
                SELECT product_id, quantity, price_at_add
                FROM cart_items
                WHERE cart_id = ?
            """,
                (cart_id,),
            )
            items = cursor.fetchall()

            # Build items list
            item_details = []
            for item in items:
                cursor.execute(
                    "SELECT name, category, price FROM products WHERE id = ?",
                    (item["product_id"],),
                )
                product = cursor.fetchone()
                item_details.append(
                    {
                        "product_id": item["product_id"],
                        "product_name": product["name"],
                        "category": product["category"],
                        "quantity": item["quantity"],
                        "price": item["price_at_add"],
                        "subtotal": item["quantity"] * item["price_at_add"],
                    }
                )

            # Calculate totals
            totals = self._calculate_cart_totals(conn, cart_id, item_details)
        else:
            # Create a new cart for the customer
            cart_id = self.create_cart(customer_id)
            item_details = []
            totals = {"subtotal": 0, "discount": 0, "total": 0}

        conn.close()

        return {
            "cart_id": cart_id,
            "customer_id": customer_id,
            "items": item_details,
            "totals": totals,
        }

    def _calculate_cart_totals(
        self, conn, cart_id: str, item_details: list[dict] = None
    ) -> dict[str, Any]:
        """Calculate cart totals: subtotal, discount, total.

        Args:
            conn: SQLite connection
            cart_id: UUID of the cart
            item_details: pre-fetched item details (optional)

        Returns:
            Dict with subtotal, discount, total
        """
        if item_details is None:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT product_id, quantity, price_at_add
                FROM cart_items
                WHERE cart_id = ?
            """,
                (cart_id,),
            )
            rows = cursor.fetchall()
            item_details = [
                {
                    "product_id": row["product_id"],
                    "quantity": row["quantity"],
                    "price": row["price_at_add"],
                    "subtotal": row["quantity"] * row["price_at_add"],
                }
                for row in rows
            ]

        subtotal = sum(item["subtotal"] for item in item_details)

        # Apply offers/discounts - for now, no discount (0)
        discount = 0

        # Total = subtotal - discount
        total = subtotal - discount

        return {
            "subtotal": subtotal,
            "discount": discount,
            "total": total,
        }
