"""Seed the PayFlow demo data: one EXPLAINED and one UNRESOLVED investigation.

Run this AFTER starting the backend (or standalone — it writes directly to the
same SQLite DB the backend uses). It is idempotent (safe to re-run).

    cd backend
    python seed_demo.py
"""
import sys
from pathlib import Path

# Make the backend importable (mirrors app.main path setup) so that
# `from app.db.session import engine` works even when run standalone.
_BACKEND = Path(__file__).parent
for _p in (_BACKEND, _BACKEND / "app", _BACKEND / "app" / "db"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sqlite3
import time

from app.services.investigation import FinancialInvestigationService
from app.db.session import engine
from app.db import models as db_models

# Always use the exact same database file the backend engine uses, so the seeded
# demo data is visible to the running API.
DB_PATH = engine.url.database


def _seed_explained(cur, now):
    pid, rid, sid = "pay-inv-demo-001", "ref-inv-demo-001", "sett-inv-demo-001"
    for t in (
        "DELETE FROM investigations WHERE settlement_id=?",
        "DELETE FROM settlements WHERE id=?",
        "DELETE FROM refunds WHERE payment_id=?",
        "DELETE FROM fees WHERE payment_id=?",
        "DELETE FROM taxes WHERE payment_id=?",
        "DELETE FROM payments WHERE id=?",
    ):
        cur.execute(t, (sid if "settlement" in t else pid,))
    cur.execute(
        "INSERT INTO payments (id,order_id,customer_id,amount,status,simulation_mode,trace_id,created_at,completed_at) "
        "VALUES (?,?,?,?,?,?,?,?,?)",
        (pid, "ord-inv-demo-001", "cust-001", 1200000, "successful", 1, "trace_pinv", now, now),
    )
    cur.execute(
        "INSERT INTO refunds (id,payment_id,amount,reason,status,trace_id,created_at,resolved_at) "
        "VALUES (?,?,?,?,?,?,?,?)",
        (rid, pid, 150000, "customer_partial_return", "processed", "trace_rinv", now, now),
    )
    cur.execute(
        "INSERT INTO settlements (id,payment_id,expected_amount,actual_amount,status,calculated_at,reconciled_at,trace_id) "
        "VALUES (?,?,?,?,?,?,?,?)",
        (sid, pid, 1200000, 1350000, "investigation_required", now, None, "trace_sinv"),
    )
    return sid


def _seed_unresolved(cur, now):
    # Tied to the 4th headphone (prod-005, Noise Canceling Headphones, Rs 8,500)
    pid, sid = "pay-unres-demo-001", "sett-unres-demo-001"
    for t in (
        "DELETE FROM investigations WHERE settlement_id=?",
        "DELETE FROM settlements WHERE id=?",
        "DELETE FROM refunds WHERE payment_id=?",
        "DELETE FROM fees WHERE payment_id=?",
        "DELETE FROM taxes WHERE payment_id=?",
        "DELETE FROM payments WHERE id=?",
    ):
        cur.execute(t, (sid if "settlement" in t else pid,))
    cur.execute(
        "INSERT INTO payments (id,order_id,customer_id,amount,status,simulation_mode,trace_id,created_at,completed_at) "
        "VALUES (?,?,?,?,?,?,?,?,?)",
        (pid, "ORD-HP5-001", "cust-001", 850000, "successful", 1, "trace_punres", now, now),
    )
    cur.execute(
        "INSERT INTO settlements (id,payment_id,expected_amount,actual_amount,status,calculated_at,reconciled_at,trace_id) "
        "VALUES (?,?,?,?,?,?,?,?)",
        (sid, pid, 850000, 650000, "investigation_required", now, None, "trace_sunres"),
    )
    return sid


def main():
    # Ensure the full schema exists. In normal local runs the backend's app.main
    # already did this via create_all, but when this script runs standalone (e.g.
    # inside a fresh container, before uvicorn starts) the tables may not exist
    # yet. Create them here so the raw INSERTs below never hit "no such table".
    db_models.Base.metadata.create_all(bind=engine)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    now = int(time.time())
    explained_sid = _seed_explained(cur, now)
    unresolved_sid = _seed_unresolved(cur, now)
    conn.commit()
    conn.close()

    svc = FinancialInvestigationService()
    exp = svc.start_investigation(explained_sid)
    unr = svc.start_investigation(unresolved_sid)
    print("EXPLAINED  ->", exp["status"], "diff=Rs%d" % exp["difference"], "conf=", exp["confidence"])
    print("UNRESOLVED ->", unr["status"], "diff=Rs%d" % unr["difference"], "conf=", unr["confidence"])
    print("Done. Open Reconciliation / Investigations in the UI.")


if __name__ == "__main__":
    main()
