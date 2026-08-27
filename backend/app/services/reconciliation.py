"""Reconciliation Service for PayFlow Intelligence.

Checks reconciliation status by comparing expected vs actual settlement amounts.
Determines status: RECONCILED, EXPLAINED, INVESTIGATION_REQUIRED, UNRESOLVED, RESOLVED.

Per TRD Section 13 and Phase 5 deliverables.
"""

import os
import sqlite3
from typing import Any

DEFAULT_DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "payflow.db"))


class ReconciliationService:
    """Reconciliation logic for comparing expected vs actual settlement amounts."""

    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self.db_path = db_path

    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self):
        """Initialize reconciliation records table."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reconciliation_records (
                id TEXT PRIMARY KEY,
                settlement_id TEXT NOT NULL,
                expected_amount INTEGER NOT NULL,
                actual_amount INTEGER NOT NULL,
                difference INTEGER NOT NULL,
                status TEXT NOT NULL,
                explanation TEXT,
                confidence_score FLOAT,
                recommended_action TEXT,
                trace_id TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now'))
            )
        """)
        conn.commit()
        conn.close()

    def __enter__(self):
        self._init_schema()
        return self

    def __exit__(self, *args):
        pass

    def check_reconciliation(self, settlement_id: str) -> dict[str, Any]:
        """Check reconciliation status for a settlement.

        Calculates the difference between expected and actual amounts.
        Determines status based on the difference and available evidence.

        Args:
            settlement_id: UUID of the settlement record

        Returns:
            Dict with reconciliation status, difference, explanation, and recommended action
        """
        self._init_schema()
        conn = self._get_connection()
        cursor = conn.cursor()

        # Get settlement
        cursor.execute(
            "SELECT expected_amount, actual_amount, payment_id, trace_id FROM settlements WHERE id = ?",
            (settlement_id,),
        )
        settlement = cursor.fetchone()

        if not settlement:
            conn.close()
            return {
                "status": "error",
                "difference": None,
                "explanation": "Settlement not found",
                "confidence": 0.0,
                "recommended_action": "error",
            }

        expected = settlement["expected_amount"]
        actual = settlement["actual_amount"]
        difference = expected - actual
        trace_id = settlement["trace_id"]
        payment_id = settlement["payment_id"]

        # Get payment, fees, taxes, refunds for evidence
        cursor.execute("SELECT * FROM fees WHERE payment_id = ?", (payment_id,))
        fees = cursor.fetchall() if cursor.rowcount else []

        cursor.execute("SELECT * FROM taxes WHERE payment_id = ?", (payment_id,))
        taxes = cursor.fetchall() if cursor.rowcount else []

        cursor.execute("SELECT * FROM refunds WHERE payment_id = ?", (payment_id,))
        refunds = cursor.fetchall() if cursor.rowcount else []

        # Get timeline events for evidence
        cursor.execute(
            "SELECT event_type, description FROM timeline_events WHERE payment_id = ? ORDER BY event_at ASC",
            (payment_id,),
        )
        timeline_events = cursor.fetchall() if cursor.rowcount else []

        # Build explanation and determine status
        if difference == 0:
            # Fully reconciled
            explanation = "Settlement reconciled: expected and actual amounts match"
            confidence = 1.0
            status = "RECONCILED"
            recommended_action = "no_action_required"

        elif difference > 0:
            # Expected > Actual - find evidence
            evidence_items = []
            total_evidence = 0

            # Check fees
            for fee in fees:
                evidence_items.append(
                    {
                        "item": fee["name"],
                        "amount": fee["amount"],
                        "trace": fee["trace_id"],
                    }
                )
                total_evidence += fee["amount"]

            # Check taxes
            for tax in taxes:
                evidence_items.append(
                    {
                        "item": tax["name"],
                        "amount": tax["amount"],
                        "trace": tax["trace_id"],
                    }
                )
                total_evidence += tax["amount"]

            # Check refunds (negative = reduces the gap)
            for refund in refunds:
                evidence_items.append(
                    {
                        "item": (
                            refund["reason"]
                            if "reason" in refund.keys() and refund["reason"]
                            else "refund"
                        ),
                        "amount": refund["amount"],
                        "trace": refund["trace_id"],
                    }
                )
                total_evidence += refund["amount"]

            # Also check if timeline events mention anything relevant
            relevant_evidence = [e for e in evidence_items if e["amount"] > 0]

            if relevant_evidence and total_evidence >= abs(difference):
                # Evidence explains the difference
                explanation = self._build_explanation(
                    difference, relevant_evidence, total_evidence
                )
                confidence = min(0.9 + (total_evidence / abs(difference)) * 0.1, 1.0)
                status = "EXPLAINED"
                recommended_action = "no_action_required"
            else:
                # Partial or no evidence
                explanation = self._build_partial_explanation(
                    difference, relevant_evidence, total_evidence
                )
                confidence = 0.5
                status = "INVESTIGATION_REQUIRED"
                recommended_action = "human_review_required"

        else:
            # Expected < Actual - overpayment
            difference_abs = abs(difference)

            # Similar evidence check for overpayment
            evidence_items = []
            for fee in fees:
                evidence_items.append(
                    {
                        "item": fee["name"],
                        "amount": fee["amount"],
                        "trace": fee["trace_id"],
                    }
                )
            for tax in taxes:
                evidence_items.append(
                    {
                        "item": tax["name"],
                        "amount": tax["amount"],
                        "trace": tax["trace_id"],
                    }
                )
            for refund in refunds:
                evidence_items.append(
                    {
                        "item": "refund",
                        "amount": refund["amount"],
                        "trace": refund["trace_id"],
                    }
                )

            relevant_evidence = [e for e in evidence_items if e["amount"] > 0]

            if relevant_evidence and total_evidence >= difference_abs:
                explanation = self._build_explanation(
                    difference_abs, relevant_evidence, total_evidence
                )
                confidence = min(0.9 + (total_evidence / difference_abs) * 0.1, 1.0)
                status = "EXPLAINED"
                recommended_action = "no_action_required"
            else:
                explanation = f"Overpayment detected: actual amount exceeds expected. No evidence found explaining the overpayment difference of ₹{difference_abs}. Human review recommended."
                confidence = 0.5
                status = "UNRESOLVED"
                recommended_action = "human_review_required"

        # Store reconciliation record
        cursor.execute(
            """INSERT INTO reconciliation_records
               (settlement_id, expected_amount, actual_amount, difference, status, explanation, confidence_score, recommended_action, trace_id)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                settlement_id,
                expected,
                actual,
                difference,
                status,
                explanation,
                confidence,
                recommended_action,
                trace_id,
            ),
        )

        conn.commit()
        conn.close()

        return {
            "status": status,
            "difference": difference,
            "explanation": explanation,
            "confidence": confidence,
            "recommended_action": recommended_action,
            "evidence": {
                "fees": [
                    {"item": f["name"], "amount": f["amount"], "trace": f["trace_id"]}
                    for f in fees
                ],
                "taxes": [
                    {"item": t["name"], "amount": t["amount"], "trace": t["trace_id"]}
                    for t in taxes
                ],
                "refunds": [
                    {
                        "item": r["reason"] if "reason" in r.keys() else "refund",
                        "amount": r["amount"],
                        "trace": r["trace_id"],
                    }
                    for r in refunds
                ],
            },
        }

    def _build_explanation(
        self, difference: int, evidence: list, total_evidence: int
    ) -> str:
        """Build natural-language explanation from evidence records."""
        if difference > 0:
            parts = []
            for item in evidence[:3]:
                parts.append("₹{0} {1}".format(item["amount"] // 100, item["item"]))
            explanation = "Difference of ₹{0} explained by: {1}".format(
                difference // 100, ", ".join(parts)
            )
        else:
            parts = []
            for item in evidence[:3]:
                parts.append("₹{0} {1}".format(item["amount"] // 100, item["item"]))
            explanation = "Difference of ₹{0} explained by: {1}".format(
                abs(difference) // 100, ", ".join(parts)
            )
        return explanation

    def _build_partial_explanation(
        self, difference: int, evidence: list, total_evidence: int
    ) -> str:
        """Build partial explanation when some evidence is found but not enough."""
        if difference > 0:
            if evidence:
                item = evidence[0]
                explanation = "Partial evidence found: ₹{0} {1} identified. Remaining difference ₹{2} unexplained. Human review required.".format(
                    item["amount"] // 100, item["item"], difference - item["amount"]
                )
            else:
                explanation = f"No evidence found explaining difference of ₹{difference // 100}. Human review required."
        else:
            if evidence:
                item = evidence[0]
                explanation = "Partial evidence found: ₹{0} {1} identified. Remaining difference ₹{2} unexplained. Human review required.".format(
                    item["amount"] // 100,
                    item["item"],
                    abs(difference) - item["amount"],
                )
            else:
                explanation = f"No evidence found explaining difference of ₹{abs(difference) // 100}. Human review required."
        return explanation

    def get_reconciliation(self, reconciliation_id: str) -> dict[str, Any]:
        """Get reconciliation details by ID."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM reconciliation_records WHERE id = ?",
            (reconciliation_id,),
        )
        rec = cursor.fetchone()

        if not rec:
            conn.close()
            return {"error": "Reconciliation record not found"}

        cursor.execute(
            "SELECT event_type, description FROM timeline_events WHERE payment_id = ? ORDER BY event_at ASC LIMIT 5",
            (rec["payment_id"],),
        )
        timeline = cursor.fetchall() if cursor.rowcount else []

        conn.close()

        return {
            "id": rec["id"],
            "settlement_id": rec["settlement_id"],
            "expected_amount": rec["expected_amount"],
            "actual_amount": rec["actual_amount"],
            "difference": rec["difference"],
            "status": rec["status"],
            "explanation": rec["explanation"],
            "confidence": rec["confidence_score"],
            "recommended_action": rec["recommended_action"],
            "trace_id": rec["trace_id"],
            "created_at": rec["created_at"],
            "resolved_at": rec["resolved_at"],
            "timeline_events": [
                {"event_type": e["event_type"], "description": e["description"]}
                for e in timeline
            ],
        }
