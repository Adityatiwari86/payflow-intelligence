"""Transaction Timeline Service for PayFlow Intelligence.

Generates chronological timeline events per TRD Section 12.
Events populated from actual database records with trace_id.

Each event has: event_type, description, event_at (timestamp), trace_id.
"""

import os
import sqlite3
from typing import Any

DEFAULT_DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "payflow.db"))


class TransactionTimelineService:
    """Generates chronological timeline events from payment records."""

    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self.db_path = db_path

    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def get_timeline(self, payment_id: str) -> dict[str, Any]:
        """Get the full transaction timeline for a payment.

        Returns ordered timeline events from order creation through
        settlement reconciliation.

        Args:
            payment_id: UUID of the payment record

        Returns:
            Dict with timeline events ordered chronologically
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT event_type, description, event_at
            FROM timeline_events
            WHERE payment_id = ?
            ORDER BY event_at ASC, id ASC
        """,
            (payment_id,),
        )

        events = cursor.fetchall()

        # Also get settlement and payment info for context
        cursor.execute(
            "SELECT expected_amount, actual_amount, status FROM settlements WHERE payment_id = ?",
            (payment_id,),
        )
        settlement = cursor.fetchone()

        cursor.execute(
            "SELECT amount, status FROM payments WHERE id = ?", (payment_id,)
        )
        payment = cursor.fetchone()

        conn.close()

        return {
            "payment_id": payment_id,
            "timeline_events": [
                {
                    "event_type": e["event_type"],
                    "description": e["description"],
                    "event_at": e["event_at"],
                }
                for e in events
            ],
            "settlement": (
                {
                    "expected_amount": (
                        settlement["expected_amount"] if settlement else None
                    ),
                    "actual_amount": (
                        settlement["actual_amount"] if settlement else None
                    ),
                    "status": settlement["status"] if settlement else None,
                }
                if settlement
                else None
            ),
            "payment": (
                {
                    "amount": payment["amount"] if payment else None,
                    "status": payment["status"] if payment else None,
                }
                if payment
                else None
            ),
        }

    def get_timeline_summary(self, payment_id: str) -> dict[str, Any]:
        """Get a summarized view of the transaction timeline.

        Returns key milestones and final status.
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        # Get the last event status
        cursor.execute(
            """
            SELECT event_type, description, event_at
            FROM timeline_events
            WHERE payment_id = ?
            ORDER BY event_at DESC
            LIMIT 1
        """,
            (payment_id,),
        )

        last_event = cursor.fetchone()

        # Get settlement status
        cursor.execute(
            "SELECT status, expected_amount, actual_amount FROM settlements WHERE payment_id = ?",
            (payment_id,),
        )
        settlement = cursor.fetchone()

        # Count events by type
        cursor.execute(
            """SELECT event_type, COUNT(*) as cnt
                           FROM timeline_events
                           WHERE payment_id = ?
                           GROUP BY event_type""",
            (payment_id,),
        )
        event_counts = cursor.fetchall()

        conn.close()

        return {
            "payment_id": payment_id,
            "final_event": (
                {
                    "type": last_event["event_type"] if last_event else None,
                    "description": last_event["description"] if last_event else None,
                }
                if last_event
                else None
            ),
            "settlement_status": settlement["status"] if settlement else None,
            "expected_amount": settlement["expected_amount"] if settlement else None,
            "actual_amount": settlement["actual_amount"] if settlement else None,
            "event_counts": {row["event_type"]: row["cnt"] for row in event_counts},
            "total_events": sum(row["cnt"] for row in event_counts),
        }
