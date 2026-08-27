"""Trace ID utilities for PayFlow Intelligence.

Every commerce and financial record carries a trace_id that flows through the system:
trace_id format: payflow_{entity}_{timestamp}_{random}

Examples:
- payflow_order_20240115_abc123
- payflow_payment_20240115_abc123
- payflow_settlement_20240115_abc123
- payflow_reconciliation_20240115_abc123
- payflow_investigation_20240115_abc123
"""

import random
import string
import time


def generate_trace_id(entity: str = "unknown") -> str:
    """Generate a trace ID for end-to-end tracking.

    Format: payflow_{entity}_{timestamp}_{random_hex}

    Examples:
    - payflow_order_1724824800_a3f2
    - payflow_payment_1724824800_7c9d
    - payflow_settlement_1724824800_b1e2

    The trace_id propagates from Order → Payment → Settlement →
    Reconciliation → Investigation, enabling full auditability.
    """

    timestamp = int(time.time())
    random_hex = "".join(random.choices(string.hexdigits.lower(), k=4))

    # Normalize entity name (shorten if too long)
    entity_short = entity.replace(" ", "_")[:20]

    trace_id = f"payflow_{entity_short}_{timestamp}_{random_hex}"
    return trace_id


# ──────────────────────────────────────────────────────────────────────
# Propagate trace_id across entities
# ──────────────────────────────────────────────────────────────────────
def propagate_trace_id(db_obj, entity_type: str, existing_trace_id: str = None) -> str:
    """Propagate trace_id to a database object.

    If existing_trace_id provided, reuse it (for end-to-end tracing).
    Otherwise, generate new trace_id.

    Returns the trace_id that was set on the object.
    """
    if existing_trace_id:
        # Reuse existing trace_id for continuity
        return existing_trace_id
    else:
        # Generate new trace_id
        new_trace = generate_trace_id(entity_type)
        db_obj.trace_id = new_trace
        return new_trace
