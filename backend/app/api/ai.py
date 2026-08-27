"""AI API router for PayFlow Intelligence.

Handles AI-powered features and intent understanding.
"""

from fastapi import APIRouter, Body, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.intent_extraction import extract_intent

router = APIRouter(tags=["ai"])


@router.post("/extract-intent")
async def extract_intent_endpoint(
    payload: dict = Body(...),
    db: Session = Depends(get_db),
):
    """Extract structured intent from natural language query.

    Expects JSON body: {"query": "wireless headphones under 5000 for gaming"}
    """
    query = payload.get("query", "")
    intent = extract_intent(query)
    return {"intent": intent}


@router.get("/health")
async def ai_health():
    """AI service health check."""
    return {"status": "operational", "model": "rule-based deterministic"}
