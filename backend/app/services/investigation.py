"""AI Financial Investigation Service for PayFlow Intelligence.

Investigates evidence when reconciliation shows a mismatch between
expected and actual settlement amounts.

Per TRD Section 4.3 Logic Flow:
1. Calculate difference = expected_amount - actual_amount
2. If difference = 0 → status = "explained", recommended_action = "no_action"
3. If difference ≠ 0:
   a. Query all Fee, Tax, Refund records for the payment
   b. Recalculate expected_amount from available records
   c. If recalculated expected matches actual → status = "explained"
   d. If no evidence explains difference → status = "unresolved", recommended_action = "human_review"

AI Safety Rules:
- AI MUST NOT fabricate evidence or invent root causes
- AI explanation MUST reference actual record trace_ids only
- Confidence score: 0.0-1.0 based on number of evidence items found
- If confidence < 0.5 → always recommend human_review

Investigation Statuses (from TRD Section 13):
- OPEN - investigation started
- AI_ANALYZING - AI is analyzing evidence
- HUMAN_REVIEW - human review required
- RESOLVED - investigation resolved
- CLOSED - investigation closed
"""

import os
import sqlite3
import time
import uuid
from typing import Any

DEFAULT_DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "payflow.db"))


class FinancialInvestigationService:
    """Investigates financial discrepancies from reconciliation mismatches."""

    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self.db_path = db_path

    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self):
        """Initialize investigations table."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS investigations (
                id TEXT PRIMARY KEY,
                settlement_id TEXT NOT NULL,
                status TEXT NOT NULL,
                difference INTEGER,
                explanation TEXT,
                confidence_score FLOAT,
                recommended_action TEXT,
                start_time INTEGER,
                end_time INTEGER,
                trace_id TEXT NOT NULL
            )
        """)
        conn.commit()
        conn.close()

    def __enter__(self):
        self._init_schema()
        return self

    def __exit__(self, *args):
        pass

    def start_investigation(self, settlement_id: str) -> dict[str, Any]:
        """Start an AI investigation for a settlement mismatch.

        Logic flow per TRD Section 4.3:
        1. Calculate difference = expected_amount - actual_amount
        2. If difference = 0 → status = "explained", recommended_action = "no_action"
        3. If difference ≠ 0:
           a. Query all Fee, Tax, Refund records for the payment
           b. Recalculate expected_amount from available records
           c. If recalculated expected matches actual → status = "explained"
           d. If no evidence explains difference → status = "unresolved", recommended_action = "human_review"

        Args:
            settlement_id: UUID of the settlement record to investigate

        Returns:
            Investigation output per TRD Section 4.3 schema
        """
        self._init_schema()
        conn = self._get_connection()
        cursor = conn.cursor()

        # 1. Get settlement details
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
                "evidence": [],
                "recommended_action": "error",
            }

        expected = settlement["expected_amount"]
        actual = settlement["actual_amount"]
        difference = expected - actual
        payment_id = settlement["payment_id"]
        trace_id = settlement["trace_id"]

        # 2. If difference = 0 → explained, no_action
        if difference == 0:
            # Get evidence for completeness
            evidence = self._gather_evidence(conn, payment_id)
            investigation = {
                "status": "explained",
                "difference": 0,
                "explanation": "Settlement reconciled: expected and actual amounts match. "
                "All financial records are consistent. No investigation required.",
                "confidence": 1.0,
                "evidence": evidence,
                "recommended_action": "no_action",
                "investigation_status": "RESOLVED",
                "start_time": int(time.time()),
                "end_time": int(time.time()),
                "trace_id": trace_id,
            }
            # Store investigation record
            self._store_investigation(conn, settlement_id, investigation)
            conn.close()
            return investigation

        # 3. If difference ≠ 0, gather evidence
        evidence = self._gather_evidence(conn, payment_id)

        # 4. Recalculate expected from available records
        recalculated_expected = self._recalculate_expected(conn, payment_id, difference)

        # 5. If recalculated expected matches actual → explained
        if recalculated_expected == actual:
            investigation = {
                "status": "explained",
                "difference": difference,
                "explanation": self._build_explanation(difference, evidence),
                "confidence": min(0.9 + (len(evidence) * 0.1), 1.0),
                "evidence": evidence,
                "recommended_action": "no_action",
                "investigation_status": "RESOLVED",
                "start_time": int(time.time()),
                "end_time": int(time.time()),
                "trace_id": trace_id,
            }
            # Store investigation record
            self._store_investigation(conn, settlement_id, investigation)
            conn.close()
            return investigation

        # 6. If no evidence explains difference → unresolved, human_review
        if not evidence or len(evidence) == 0:
            investigation = {
                "status": "unresolved",
                "difference": difference,
                "explanation": f"No evidence found explaining difference of ₹{abs(difference) // 100}. "
                "Human review required to resolve the mismatch.",
                "confidence": 0.3,
                "evidence": [],
                "recommended_action": "human_review",
                "investigation_status": "HUMAN_REVIEW",
                "start_time": int(time.time()),
                "end_time": None,
                "trace_id": trace_id,
            }
            # Store investigation record
            self._store_investigation(conn, settlement_id, investigation)
            conn.close()
            return investigation

        # 7. Partial evidence - some items found but not fully explaining
        investigation = {
            "status": "investigating",
            "difference": difference,
            "explanation": self._build_partial_explanation(difference, evidence),
            "confidence": min(0.5 + (len(evidence) * 0.1), 0.89),
            "evidence": evidence,
            "recommended_action": "human_review_required",
            "investigation_status": "AI_ANALYZING",
            "start_time": int(time.time()),
            "trace_id": trace_id,
            "end_time": None,
        }
        # Store investigation record
        self._store_investigation(conn, settlement_id, investigation)
        conn.close()
        return investigation

    def _gather_evidence(self, conn, payment_id: str) -> list[dict[str, Any]]:
        """Gather all fee, tax, and refund records as evidence."""
        evidence = []

        # Get fees
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, name, amount, trace_id FROM fees WHERE payment_id = ?",
            (payment_id,),
        )
        for row in cursor.fetchall():
            evidence.append(
                {
                    "item": row["name"],
                    "amount": row["amount"],
                    "trace": row["trace_id"],
                    "type": "fee",
                }
            )

        # Get taxes
        cursor.execute(
            "SELECT id, name, amount, trace_id FROM taxes WHERE payment_id = ?",
            (payment_id,),
        )
        for row in cursor.fetchall():
            evidence.append(
                {
                    "item": row["name"],
                    "amount": row["amount"],
                    "trace": row["trace_id"],
                    "type": "tax",
                }
            )

        # Get refunds
        cursor.execute(
            "SELECT id, amount, trace_id FROM refunds WHERE payment_id = ?",
            (payment_id,),
        )
        for row in cursor.fetchall():
            evidence.append(
                {
                    "item": "refund",
                    "amount": row["amount"],
                    "trace": row["trace_id"],
                    "type": "refund",
                }
            )

        return evidence

    def _recalculate_expected(
        self, conn, payment_id: str, original_difference: int
    ) -> int:
        """Recalculate expected_amount from available fee/tax/refund records.

        If the recalculated expected matches actual, the investigation
        can be resolved as 'explained'.
        """
        cursor = conn.cursor()

        # Start with original expected
        cursor.execute(
            "SELECT expected_amount FROM settlements WHERE payment_id = ?",
            (payment_id,),
        )
        row = cursor.fetchone()
        if not row:
            return 0
        recalculated = row["expected_amount"]

        # Subtract fees (they reduce the expected amount)
        cursor.execute("SELECT amount FROM fees WHERE payment_id = ?", (payment_id,))
        for row in cursor.fetchall():
            recalculated -= row["amount"]

        # Subtract taxes (they reduce the expected amount)
        cursor.execute("SELECT amount FROM taxes WHERE payment_id = ?", (payment_id,))
        for row in cursor.fetchall():
            recalculated -= row["amount"]

        # Add refunds (they increase the expected/payable amount)
        cursor.execute("SELECT amount FROM refunds WHERE payment_id = ?", (payment_id,))
        for row in cursor.fetchall():
            recalculated += row["amount"]

        return recalculated

    def _build_explanation(
        self, difference: int, evidence: list[dict[str, Any]]
    ) -> str:
        """Build natural-language explanation from evidence records only."""

        if not evidence:
            return "No evidence found. Unable to explain the difference."

        parts = []
        for item in evidence[:4]:  # Limit to 4 evidence items for readability
            amount_rs = item["amount"] // 100
            parts.append("₹{0} {1}".format(amount_rs, item["item"]))

        explanation = "Difference of ₹{0} explained by: {1}".format(
            abs(difference) // 100, ", ".join(parts)
        )
        return explanation

    def _build_partial_explanation(
        self, difference: int, evidence: list[dict[str, Any]]
    ) -> str:
        """Build partial explanation when some evidence is found."""

        if not evidence:
            return "No evidence found explaining the difference."

        item = evidence[0]
        amount_rs = item["amount"] // 100
        remaining = abs(difference) - item["amount"]

        if remaining > 0:
            return "Partial evidence: ₹{0} {1} identified. Remaining difference ₹{2} unexplained. Human review required.".format(
                amount_rs, item["item"], remaining
            )
        else:
            return "Partial evidence: ₹{0} {1} identified. Full difference explained.".format(
                amount_rs, item["item"]
            )

    def _store_investigation(
        self, conn, settlement_id: str, investigation: dict[str, Any]
    ):
        """Store the investigation record in the database."""
        cursor = conn.cursor()

        # Check if investigation already exists
        cursor.execute(
            "SELECT id FROM investigations WHERE settlement_id = ?", (settlement_id,)
        )
        existing = cursor.fetchone()

        if existing:
            # Update existing
            cursor.execute(
                """UPDATE investigations
                   SET status = ?, difference = ?, explanation = ?, confidence_score = ?,
                       recommended_action = ?, end_time = ?
                   WHERE settlement_id = ?""",
                (
                    investigation["status"],
                    investigation["difference"],
                    investigation["explanation"],
                    investigation["confidence"],
                    investigation["recommended_action"],
                    int(time.time()) if investigation.get("end_time") else None,
                    settlement_id,
                ),
            )
        else:
            # Create new
            cursor.execute(
                """INSERT INTO investigations
                   (id, settlement_id, status, difference, explanation, confidence_score,
                    recommended_action, start_time, end_time, trace_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    str(uuid.uuid4()),
                    settlement_id,
                    investigation["status"],
                    investigation["difference"],
                    investigation["explanation"],
                    investigation["confidence"],
                    investigation["recommended_action"],
                    investigation["start_time"],
                    investigation.get("end_time"),
                    investigation["trace_id"],
                ),
            )

        conn.commit()

    def get_investigation(self, investigation_id: str) -> dict[str, Any]:
        """Get investigation details by investigation ID or settlement ID."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM investigations WHERE id = ? OR settlement_id = ? ORDER BY start_time DESC",
            (investigation_id, investigation_id),
        )
        row = cursor.fetchone()

        if not row:
            return {"error": "Investigation not found"}

        # Resolve payment via the settlement for timeline context
        cursor.execute(
            "SELECT payment_id FROM settlements WHERE id = ?", (row["settlement_id"],)
        )
        settlement_row = cursor.fetchone()
        payment_id = settlement_row["payment_id"] if settlement_row else None

        timeline = []
        latest_event = None
        if payment_id:
            cursor.execute(
                "SELECT event_type, description FROM timeline_events WHERE payment_id = ? ORDER BY event_at ASC LIMIT 5",
                (payment_id,),
            )
            timeline = cursor.fetchall()

            cursor.execute(
                "SELECT event_type, description, event_at FROM timeline_events WHERE payment_id = ? ORDER BY event_at DESC LIMIT 1",
                (payment_id,),
            )
            latest_event = cursor.fetchone()

        conn.close()

        return {
            "id": row["id"],
            "settlement_id": row["settlement_id"],
            "status": row["status"],
            "difference": row["difference"],
            "explanation": row["explanation"],
            "confidence": row["confidence_score"],
            "recommended_action": row["recommended_action"],
            "start_time": row["start_time"],
            "end_time": row["end_time"],
            "trace_id": row["trace_id"],
            "timeline_events": [
                {"event_type": e["event_type"], "description": e["description"]}
                for e in timeline
            ],
            "latest_event": (
                {
                    "event_type": latest_event["event_type"],
                    "description": latest_event["description"],
                    "event_at": latest_event["event_at"],
                }
                if latest_event
                else None
            ),
        }
