"""Payment Simulation Service for PayFlow Intelligence.

MOCK payment simulation (no real money). After ~1-2 second delay,
marks payment as successful and auto-creates associated Fee, Tax,
Refund records with deterministic amounts.

All amounts are integers in paise (₹25,000 = 2500000 paise).
"""

import asyncio
import os
import sqlite3
import uuid
from typing import Any

DEFAULT_DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "payflow.db"))


def _ensure_column(conn, table: str, column: str, ddl: str) -> None:
    """Add a column to an existing SQLite table if it is missing (idempotent)."""
    cols = {r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")


class PaymentSimulationService:
    """Simulates payments and creates deterministic financial records."""

    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self.db_path = db_path
        self._init_schema()

    def _get_connection(self):
        import sqlite3

        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self):
        """Initialize payment-related tables (preserve existing data)."""
        conn = self._get_connection()
        cursor = conn.cursor()

        # NOTE: do NOT drop tables here. Dropping wipes seeded demo/investigation
        # data on every payment simulation. Use IF NOT EXISTS instead.

        # Create payments table
        cursor.execute(
            "CREATE TABLE IF NOT EXISTS payments ("
            "id TEXT PRIMARY KEY, "
            "order_id TEXT NOT NULL, "
            "customer_id TEXT NOT NULL, "
            "amount INTEGER NOT NULL, "
            "status TEXT DEFAULT 'pending', "
            "simulation_mode BOOLEAN DEFAULT TRUE, "
            "trace_id TEXT NOT NULL, "
            "created_at TEXT DEFAULT (datetime('now')), "
            "completed_at TEXT)"
        )

        # Create fees table
        cursor.execute(
            "CREATE TABLE IF NOT EXISTS fees ("
            "id TEXT PRIMARY KEY, "
            "payment_id TEXT NOT NULL, "
            "name TEXT NOT NULL, "
            "amount INTEGER NOT NULL, "
            "rate_percentage FLOAT, "
            "calculation_rule TEXT DEFAULT '{}', "
            "trace_id TEXT NOT NULL, "
            "created_at TEXT DEFAULT (datetime('now')))"
        )

        # Create taxes table
        cursor.execute(
            "CREATE TABLE IF NOT EXISTS taxes ("
            "id TEXT PRIMARY KEY, "
            "payment_id TEXT NOT NULL, "
            "name TEXT NOT NULL, "
            "amount INTEGER NOT NULL, "
            "rate_percentage FLOAT, "
            "calculation_rule TEXT DEFAULT '{}', "
            "trace_id TEXT NOT NULL, "
            "created_at TEXT DEFAULT (datetime('now')))"
        )

        # Create refunds table
        cursor.execute(
            "CREATE TABLE IF NOT EXISTS refunds ("
            "id TEXT PRIMARY KEY, "
            "payment_id TEXT NOT NULL, "
            "amount INTEGER NOT NULL, "
            "reason TEXT, "
            "status TEXT DEFAULT 'processed', "
            "trace_id TEXT NOT NULL, "
            "created_at TEXT DEFAULT (datetime('now')), "
            "resolved_at TEXT)"
        )

        # Create settlements table
        cursor.execute(
            "CREATE TABLE IF NOT EXISTS settlements ("
            "id TEXT PRIMARY KEY, "
            "payment_id TEXT NOT NULL, "
            "expected_amount INTEGER NOT NULL, "
            "actual_amount INTEGER, "
            "status TEXT DEFAULT 'pending', "
            "calculated_at TEXT DEFAULT (datetime('now')), "
            "reconciled_at TEXT, "
            "trace_id TEXT NOT NULL)"
        )

        # Create timeline events table
        cursor.execute(
            "CREATE TABLE IF NOT EXISTS timeline_events ("
            "id TEXT PRIMARY KEY, "
            "payment_id TEXT NOT NULL, "
            "event_type TEXT NOT NULL, "
            "description TEXT, "
            "event_at TEXT DEFAULT (datetime('now')), "
            "trace_id TEXT NOT NULL)"
        )

        # Some older databases created timeline_events without trace_id;
        # add the column if it is missing so inserts never fail.
        try:
            _ensure_column(conn, "timeline_events", "trace_id", "TEXT NOT NULL DEFAULT ''")
            conn.commit()
        except sqlite3.Error:
            conn.rollback()

        conn.commit()
        conn.close()

    def __enter__(self):
        self._init_schema()
        return self

    def __exit__(self, *args):
        pass

    async def simulate_payment(
        self,
        payment_id: str,
        order_id: str,
        customer_id: str,
        amount: int,  # in paise (₹25,000 = 2500000)
        payment_method: str = "credit_card",
        delay_seconds: int = 2,
    ) -> dict[str, Any]:
        """Simulate a payment with delay, then mark as successful.

        After the delay, creates Fee, Tax, Refund records deterministically,
        calculates settlement, and returns the full simulation result.

        Args:
            payment_id: UUID of the payment record
            order_id: UUID of the associated order
            customer_id: UUID of the customer
            amount: Payment amount in paise (₹25,000 = 2500000)
            payment_method: Payment method string
            delay_seconds: Delay before success (1-3 seconds)

        Returns:
            Dict with simulation_data, timeline_events, and all created records
        """
        # Simulate processing delay
        await asyncio.sleep(delay_seconds)

        tid = str(uuid.uuid4())

        conn = self._get_connection()
        cursor = conn.cursor()

        # 1. Create/update payment record as successful
        cursor.execute(
            "INSERT OR REPLACE INTO payments "
            "(id, order_id, customer_id, amount, status, simulation_mode, trace_id, created_at, payment_method, completed_at) "
            "VALUES (?, ?, ?, ?, 'successful', 1, ?, datetime('now'), ?, datetime('now'))",
            (payment_id, order_id, customer_id, amount, tid, payment_method),
        )

        # 2. Calculate deterministic fees and taxes
        # Gateway Fee: 1.5% of payment amount
        gf_percent = 1.5
        gf_amount = int(amount * gf_percent / 100)  # in paise

        # Tax: GST @ 0.8% of payment amount
        gst_rate = 0.8
        tax_amount = int(amount * gst_rate / 100)  # in paise

        # 3. Create Gateway Fee record
        fee_id = str(uuid.uuid4())
        cursor.execute(
            "INSERT OR REPLACE INTO fees "
            "(id, payment_id, name, amount, rate_percentage, calculation_rule, trace_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (fee_id, payment_id, "Gateway Fee", gf_amount, gf_percent, "{}", tid),
        )

        # 4. Create Tax record (GST)
        tax_id = str(uuid.uuid4())
        cursor.execute(
            "INSERT OR REPLACE INTO taxes "
            "(id, payment_id, name, amount, rate_percentage, calculation_rule, trace_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (tax_id, payment_id, "GST", tax_amount, gst_rate, "{}", tid),
        )

        # 5. Create Refund record (fixed amount that makes settlement = ₹23,425)
        # ₹25,000 - ₹375 (fee) - ₹200 (tax) + refund = ₹23,425
        # → refund = ₹23,425 - ₹25,000 + ₹375 + ₹200 = ₹1,000 = 100000 paise
        refund_amount = 100000  # ₹1,000 in paise
        refund_id = str(uuid.uuid4())
        cursor.execute(
            "INSERT OR REPLACE INTO refunds "
            "(id, payment_id, amount, reason, status, trace_id) "
            "VALUES (?, ?, ?, 'Customer request', 'processed', ?)",
            (refund_id, payment_id, refund_amount, tid),
        )

        # 5. Calculate settlement
        # Formula: expected = payment_amount - total_fees - total_taxes - total_refunds
        # = 2500000 - 37500 - 20000 - 100000 = 2342500 paise (₹23,425)
        expected_amount = (
            amount - gf_amount - tax_amount - refund_amount
        )  # 2342500 paise

        actual_amount = expected_amount  # In simulation mode, actual = expected

        settlement_id = str(uuid.uuid4())
        cursor.execute(
            "INSERT OR REPLACE INTO settlements "
            "(id, payment_id, expected_amount, actual_amount, status, calculated_at, reconciled_at, trace_id) "
            "VALUES (?, ?, ?, ?, 'reconciled', datetime('now'), datetime('now'), ?)",
            (settlement_id, payment_id, expected_amount, actual_amount, tid),
        )

        # 6. Create timeline events
        # Build event list
        event_descriptions = [
            (1, "order_created", f"Order {order_id} created"),
            (
                4,
                "payment_initiated",
                f"Payment {payment_id} initiated via {payment_method}",
            ),
            (
                delay_seconds + 1,
                "payment_successful",
                f"Payment {payment_id} successful after {delay_seconds}s simulation",
            ),
            (
                delay_seconds + 2,
                "fees_calculated",
                f"Gateway Fee₹{gf_amount // 100} + GST₹{tax_amount // 100} calculated",
            ),
            (
                delay_seconds + 3,
                "refund_issued",
                f"Refund₹{refund_amount // 100} processed",
            ),
            (
                delay_seconds + 4,
                "settlement_calculated",
                f"Settlement₹{expected_amount // 100} calculated: payment₹{amount // 100} - Fee₹{gf_amount // 100} - Tax₹{tax_amount // 100} + Refund₹{refund_amount // 100}",
            ),
            (
                delay_seconds + 5,
                "settlement_reconciled",
                f"Settlement reconciled: expected₹{expected_amount // 100} = actual₹{actual_amount // 100}",
            ),
        ]

        for seq_val, event_type, description in event_descriptions:
            e_id = str(uuid.uuid4())
            cursor.execute(
                "INSERT INTO timeline_events (id, payment_id, event_type, description, trace_id, event_at) VALUES (?, ?, ?, ?, ?, datetime('now'))",
                (e_id, payment_id, event_type, description, tid),
            )

        conn.commit()
        conn.close()

        # Build timeline event list for response
        timeline = []
        for seq_val, event_type, description in event_descriptions:
            timeline.append(
                {
                    "seq": seq_val,
                    "event_type": event_type,
                    "description": description,
                }
            )

        # Build response
        simulation_data = {
            "payment_id": payment_id,
            "order_id": order_id,
            "customer_id": customer_id,
            "amount": amount,
            "amount_inr": amount // 100,
            "payment_method": payment_method,
            "status": "successful",
            "simulation_mode": True,
            "trace_id": tid,
            "gateway_fee": {
                "amount": gf_amount,
                "amount_inr": gf_amount // 100,
                "percentage": gf_percent,
            },
            "tax": {
                "amount": tax_amount,
                "amount_inr": tax_amount // 100,
                "rate": gst_rate,
            },
            "refund": {
                "amount": refund_amount,
                "amount_inr": refund_amount // 100,
                "reason": "Customer request",
            },
            "settlement": {
                "expected_amount": expected_amount,
                "expected_inr": expected_amount // 100,
                "actual_amount": actual_amount,
                "actual_inr": actual_amount // 100,
                "status": "reconciled",
            },
        }

        return {
            "payment_id": payment_id,
            "status": "successful",
            "simulation_data": simulation_data,
            "timeline_events": timeline,
            "delay_seconds": delay_seconds,
        }

    def get_payment_status(self, payment_id: str) -> dict[str, Any]:
        """Get the current status of a payment and associated records."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM payments WHERE id = ?", (payment_id,))
        payment = cursor.fetchone()

        cursor.execute("SELECT * FROM fees WHERE payment_id = ?", (payment_id,))
        fees = cursor.fetchall() if cursor.rowcount else []

        cursor.execute("SELECT * FROM taxes WHERE payment_id = ?", (payment_id,))
        taxes = cursor.fetchall() if cursor.rowcount else []

        cursor.execute("SELECT * FROM refunds WHERE payment_id = ?", (payment_id,))
        refunds = cursor.fetchall() if cursor.rowcount else []

        cursor.execute("SELECT * FROM settlements WHERE payment_id = ?", (payment_id,))
        settlement = cursor.fetchone()

        cursor.execute(
            """SELECT event_type, description, event_at FROM timeline_events WHERE payment_id = ? ORDER BY event_at ASC""",
            (payment_id,),
        )
        timeline = cursor.fetchall()

        conn.close()

        result = {}
        if payment:
            result["payment"] = dict(payment)
        if fees:
            result["fees"] = [dict(f) for f in fees]
        if taxes:
            result["taxes"] = [dict(t) for t in taxes]
        if refunds:
            result["refunds"] = [dict(r) for r in refunds]
        if settlement:
            result["settlement"] = dict(settlement)
        if timeline:
            result["timeline"] = [
                {
                    "event_type": t["event_type"],
                    "description": t["description"],
                    "event_at": t["event_at"],
                }
                for t in timeline
            ]

        return result
