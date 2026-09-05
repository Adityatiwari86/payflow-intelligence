"""Seed the PayFlow demo data: one EXPLAINED and one UNRESOLVED investigation.

Run this AFTER starting the backend (or standalone — it writes directly to the
same SQLite DB the backend uses). It is idempotent (safe to re-run).

    cd backend
    python seed_demo.py
"""
import os
import sqlite3
import sys
import time
from pathlib import Path

# Make the backend importable so we can reuse FinancialInvestigationService.
_BACKEND = Path(__file__).parent
for _p in (_BACKEND, _BACKEND / "app"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from app.services.investigation import FinancialInvestigationService

# The backend stores its DB at <backend>/payflow.db (absolute path). Use the same
# location so the seeded data is visible to the running API.
DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "payflow.db"))


def _init_schema(cur):
    """Create every table the demo data (and the investigation service) needs.

    Done with raw SQL + IF NOT EXISTS so this script never depends on the ORM
    metadata being imported correctly (which caused 'no such table' in some
    environments). Idempotent and safe to re-run.
    """
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS customers (
            id TEXT PRIMARY KEY, email TEXT UNIQUE, name TEXT,
            typical_budget INTEGER, price_sensitivity FLOAT,
            preferred_categories TEXT, preferred_brands TEXT, created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS products (
            id TEXT PRIMARY KEY, name TEXT, category TEXT, brand TEXT, price INTEGER,
            attributes TEXT, rating FLOAT, inventory INTEGER, created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS orders (
            id TEXT PRIMARY KEY, customer_id TEXT, status TEXT, subtotal INTEGER,
            discount_amount INTEGER, total_amount INTEGER, intent_snapshot TEXT, trace_id TEXT
        );
        CREATE TABLE IF NOT EXISTS payments (
            id TEXT PRIMARY KEY, order_id TEXT, customer_id TEXT, amount INTEGER,
            payment_method TEXT, status TEXT, simulation_mode INTEGER, trace_id TEXT,
            created_at TEXT, completed_at TEXT
        );
        CREATE TABLE IF NOT EXISTS fees (
            id TEXT PRIMARY KEY, payment_id TEXT, name TEXT, amount INTEGER,
            rate_percentage FLOAT, calculation_rule TEXT, trace_id TEXT
        );
        CREATE TABLE IF NOT EXISTS taxes (
            id TEXT PRIMARY KEY, payment_id TEXT, name TEXT, amount INTEGER,
            rate_percentage FLOAT, calculation_rule TEXT, trace_id TEXT
        );
        CREATE TABLE IF NOT EXISTS refunds (
            id TEXT PRIMARY KEY, payment_id TEXT, amount INTEGER, reason TEXT,
            status TEXT, trace_id TEXT, created_at TEXT, resolved_at TEXT
        );
        CREATE TABLE IF NOT EXISTS settlements (
            id TEXT PRIMARY KEY, payment_id TEXT, expected_amount INTEGER,
            actual_amount INTEGER, status TEXT, calculated_at TEXT,
            reconciled_at TEXT, trace_id TEXT
        );
        CREATE TABLE IF NOT EXISTS reconciliation_records (
            id TEXT PRIMARY KEY, settlement_id TEXT, expected_amount INTEGER,
            actual_amount INTEGER, difference INTEGER, status TEXT,
            ai_investigation_id TEXT, evidence_summary TEXT, trace_id TEXT
        );
        CREATE TABLE IF NOT EXISTS investigations (
            id TEXT PRIMARY KEY, settlement_id TEXT, status TEXT,
            difference INTEGER, explanation TEXT, confidence_score FLOAT,
            recommended_action TEXT, start_time INTEGER, end_time INTEGER, trace_id TEXT
        );
        CREATE TABLE IF NOT EXISTS timeline_events (
            id TEXT PRIMARY KEY, payment_id TEXT, event_type TEXT,
            description TEXT, trace_id TEXT, event_at INTEGER
        );
        """
    )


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
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # Guarantee the schema exists before inserting (raw SQL, no ORM dependency).
    _init_schema(cur)
    conn.commit()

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
