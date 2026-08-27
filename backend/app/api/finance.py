"""Finance API router for PayFlow Intelligence - Phase 6: AI Financial Investigation.

Handles AI investigations for settlement mismatches, investigation status,
and evidence-based findings per TRD Section 4.3.
"""

import asyncio
import os
import sqlite3

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "payflow.db"))

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.investigation import FinancialInvestigationService

router = APIRouter(tags=["finance"])


@router.post("/investigations")
async def start_investigation(
    payload: dict = Body(...),
    db: Session = Depends(get_db),
):
    """Start an AI investigation for a settlement with mismatch.

    Logic flow per TRD Section 4.3:
    1. Calculate difference = expected_amount - actual_amount
    2. If difference = 0 → status = "explained", recommended_action = "no_action"
    3. If difference ≠ 0:
       a. Query all Fee, Tax, Refund records for the payment
       b. Recalculate expected_amount from available records
       c. If recalculated expected matches actual → status = "explained"
       d. If no evidence explains difference → status = "unresolved", recommended_action = "human_review"

    Expects JSON body: {"settlement_id": "uuid-here"}

    Returns:
        Investigation output per TRD Section 4.3 schema (direct object, not wrapped).
    """
    settlement_id = payload.get("settlement_id", "")
    investig_service = FinancialInvestigationService()
    investigation = await asyncio.get_event_loop().run_in_executor(
        None,
        lambda: investig_service.start_investigation(settlement_id),
    )

    return investigation


@router.get("/investigations/{investigation_id}")
async def get_investigation(
    investigation_id: str,
    db: Session = Depends(get_db),
):
    """Get investigation details and progress.

    Returns investigation status, findings, and confidence score.

    Args:
        investigation_id: UUID of the investigation record

    Returns:
        Investigation details with timeline events and evidence
    """
    investig_service = FinancialInvestigationService()
    investigation = investig_service.get_investigation(investigation_id)

    if "error" in investigation:
        raise HTTPException(status_code=404, detail="Investigation not found")

    return {"investigation": investigation}


@router.get("/investigations")
async def list_investigations(
    db: Session = Depends(get_db),
):
    """List all investigations for the current setup.

    In a full implementation, this would filter by user/organization.
    For MVP, returns investigations from the database.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, status, difference, explanation, confidence_score, recommended_action, start_time FROM investigations"
    )
    rows = cursor.fetchall()
    conn.close()

    investments = []
    for row in rows:
        investments.append(
            {
                "id": row[0],
                "status": row[1],
                "difference": row[2],
                "explanation": row[3],
                "confidence": row[4],
                "recommended_action": row[5],
                "start_time": row[6],
            }
        )

    return {"investments": investments}


@router.get("/investigation-status/{settlement_id}")
async def investigation_status(
    settlement_id: str,
    db: Session = Depends(get_db),
):
    """Get simplified investigation status badge data.

    Returns status text and color coding for frontend display.
    """
    investig_service = FinancialInvestigationService()
    investigation = investig_service.get_investigation(settlement_id)

    status_map = {
        "explained": {"text": "Explained", "color": "green"},
        "unresolved": {"text": "Unresolved", "color": "red"},
        "investigating": {"text": "AI Analyzing", "color": "orange"},
        "RESOLVED": {"text": "Resolved", "color": "blue"},
        "HUMAN_REVIEW": {"text": "Human Review Required", "color": "red"},
        "error": {"text": "Error", "color": "gray"},
    }

    if "error" in investigation:
        # No investigation record yet - derive badge from settlement state
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT status, expected_amount, actual_amount FROM settlements WHERE id = ?",
            (settlement_id,),
        )
        row = cursor.fetchone()
        conn.close()

        if not row:
            raise HTTPException(status_code=404, detail="Settlement not found")

        settlement_status, expected, actual = row[0], row[1], row[2]
        difference = (expected or 0) - (actual or 0) if actual is not None else None
        if settlement_status == "reconciled" or difference == 0:
            s = "explained"
        elif difference:
            s = "unresolved"
        else:
            s = "error"
        investigation = {
            "status": s,
            "difference": difference,
            "confidence": 1.0 if s == "explained" else None,
        }

    s = investigation.get("status", "error")
    status_info = status_map.get(s, status_map["error"])

    return {
        "settlement_id": settlement_id,
        "status": s,
        "status_text": status_info["text"],
        "status_color": status_info["color"],
        "difference": investigation.get("difference"),
        "difference_inr": (
            abs(investigation.get("difference", 0)) // 100
            if investigation.get("difference")
            else 0
        ),
        "confidence": investigation.get("confidence"),
    }


@router.get("/settlements")
async def list_settlements():
    """List all settlements with reconciliation status for the dashboard."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, expected_amount, actual_amount, status, calculated_at FROM settlements ORDER BY calculated_at DESC"
    )
    rows = cursor.fetchall()
    conn.close()

    status_map = {
        "reconciled": "RECONCILED",
        "explained": "EXPLAINED",
        "unresolved": "UNRESOLVED",
        "investigation_required": "INVESTIGATION_REQUIRED",
        "error": "Error",
    }

    settlements = []
    for row in rows:
        settlement_id, expected_amount, actual_amount, status, calculated_at = row
        # Map internal status to frontend display status
        display_status = (
            status_map.get(status.lower(), status or "Error") if status else "Error"
        )
        settlements.append(
            {
                "settlement_id": settlement_id,
                "expected_amount": expected_amount,
                "actual_amount": actual_amount,
                "reconciliation": {"status": display_status},
            }
        )

    return settlements
