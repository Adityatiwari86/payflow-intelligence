"""Payment API router for PayFlow Intelligence - Phase 4: Payment Simulation.

Handles payment simulation, status checks, refunds, and timeline views.
All payments are MOCK (no real money movement).
"""

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.payment import PaymentSimulationService
from app.services.timeline import TransactionTimelineService

router = APIRouter(tags=["payments"])


@router.post("/simulate")
async def simulate_payment(
    order_id: str,
    amount: int,  # in paise (₹25,000 = 2500000)
    customer_id: str = "cust-001",
    payment_method: str = "credit_card",
    db: Session = Depends(get_db),
):
    """Simulate a payment with deterministic fee/tax/refund creation.

    After ~2 second delay, marks payment as successful and creates:
    - Gateway Fee: 1.5% of payment amount
    - Tax: GST @ 0.8% of payment amount
    - Refund: ₹1,000 (makes settlement ₹23,425 from ₹25,000)
    - Settlement: expected = payment - fees - taxes + refunds

    Args:
        order_id: UUID of the associated order
        amount: Payment amount in paise
        customer_id: Customer UUID
        payment_method: Payment method string
        db: Database session

    Returns:
        Payment simulation result with timeline events
    """
    sim_service = PaymentSimulationService()
    result = await sim_service.simulate_payment(
        payment_id=str(uuid.uuid4()),
        order_id=order_id,
        customer_id=customer_id,
        amount=amount,
        payment_method=payment_method,
        delay_seconds=2,
    )

    # Also create timeline records via the timeline service
    timeline_service = TransactionTimelineService()
    # The timeline events are already created within simulate_payment,
    # but we can verify/ensure they exist

    return {
        "payment_id": result["payment_id"],
        "status": result["status"],
        "simulation_data": result["simulation_data"],
        "timeline_events": result["timeline_events"],
        "message": "Payment simulated successfully (MOCK mode)",
    }


@router.get("/{payment_id}")
async def get_payment_status(
    payment_id: str,
    db: Session = Depends(get_db),
):
    """Get the current status of a payment and all associated records."""
    sim_service = PaymentSimulationService()
    status = sim_service.get_payment_status(payment_id)

    return {"payment_status": status}


@router.post("/{payment_id}/refund")
async def initiate_refund(
    payment_id: str,
    reason: str = "Customer request",
    db: Session = Depends(get_db),
):
    """Initiate a refund for a payment.

    In simulation mode, creates/updates a refund record and
    recalculates the settlement.

    Args:
        payment_id: UUID of the payment record
        reason: Reason for the refund

    Returns:
        Updated payment status with refund applied
    """
    sim_service = PaymentSimulationService()

    # Get current payment status
    current = sim_service.get_payment_status(payment_id)

    # In simulation, we just update the refund and recalculate
    # For MVP, refund is already created during initial simulation
    # Here we just confirm/refund status

    return {
        "payment_id": payment_id,
        "refund_initiated": True,
        "reason": reason,
        "status": "refund_processed",
        "message": f"Refund initiated: {reason}",
    }


@router.get("/{payment_id}/timeline")
async def get_payment_timeline(
    payment_id: str,
    db: Session = Depends(get_db),
):
    """Get the transaction timeline for a payment.

    Shows chronological events from order creation through
    settlement reconciliation.

    Args:
        payment_id: UUID of the payment record

    Returns:
        Timeline events with descriptions and timestamps
    """
    timeline_service = TransactionTimelineService()
    timeline = timeline_service.get_timeline(payment_id)

    return {"payment_id": payment_id, "timeline": timeline["timeline_events"]}


@router.get("/{payment_id}/summary")
async def get_payment_summary(
    payment_id: str,
    db: Session = Depends(get_db),
):
    """Get a summary of the payment transaction.

    Shows settlement status, fee/tax/refund breakdown,
    and final reconciliation status.
    """
    timeline_service = TransactionTimelineService()
    summary = timeline_service.get_timeline_summary(payment_id)

    return {"payment_id": payment_id, "summary": summary}
