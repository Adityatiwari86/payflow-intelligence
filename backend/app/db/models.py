"""SQLAlchemy ORM models for PayFlow Intelligence.

Mirror of the table definitions in simple_setup.py, using SQLAlchemy ORM
so that main.py's `db_models.Base.metadata.create_all()` works correctly.
"""

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    func,
)

# Create metadata and Base
metadata = MetaData()
Base = type("Base", (), {"metadata": metadata})()

# ──────────────────────────────────────────────────────────────────────
# Table definitions (matching simple_setup.py)
# ──────────────────────────────────────────────────────────────────────

customers = Table(
    "customers",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("email", String(255), unique=True),
    Column("name", String(255)),
    Column("typical_budget", Integer),
    Column("price_sensitivity", Float, default=0.0),
    Column("preferred_categories", JSON, default="[]"),
    Column("preferred_brands", JSON, default="[]"),
    Column("created_at", DateTime, default=func.now()),
)

products = Table(
    "products",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("name", String(255), nullable=False),
    Column("category", String(100), nullable=False),
    Column("brand", String(100)),
    Column("price", Integer, nullable=False),
    Column("attributes", JSON, default="{}"),
    Column("rating", Float, default=0),
    Column("inventory", Integer, default=0),
    Column("created_at", DateTime, default=func.now()),
)

orders = Table(
    "orders",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("customer_id", String(36), ForeignKey("customers.id")),
    Column("status", String(50), default="pending"),
    Column("subtotal", Integer, nullable=False),
    Column("discount_amount", Integer, default=0),
    Column("total_amount", Integer, nullable=False),
    Column("intent_snapshot", JSON, default="{}"),
    Column("trace_id", String(255)),
)

payments = Table(
    "payments",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("order_id", String(36), ForeignKey("orders.id")),
    Column("customer_id", String(36), ForeignKey("customers.id")),
    Column("amount", Integer, nullable=False),
    Column("payment_method", String(50)),
    Column("status", String(50), default="pending"),
    Column("simulation_mode", Boolean, default=True),
    Column("trace_id", String(255)),
    Column("created_at", DateTime),
    Column("completed_at", DateTime),
)

fees = Table(
    "fees",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("payment_id", String(36), ForeignKey("payments.id")),
    Column("name", String(100)),
    Column("amount", Integer),
    Column("rate_percentage", Float),
    Column("calculation_rule", JSON, default="{}"),
    Column("trace_id", String(255)),
)

taxes = Table(
    "taxes",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("payment_id", String(36), ForeignKey("payments.id")),
    Column("name", String(100)),
    Column("amount", Integer),
    Column("rate_percentage", Float),
    Column("calculation_rule", JSON, default="{}"),
    Column("trace_id", String(255)),
)

refunds = Table(
    "refunds",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("payment_id", String(36), ForeignKey("payments.id")),
    Column("amount", Integer),
    Column("reason", String(255)),
    Column("status", String(50), default="processed"),
    Column("trace_id", String(255)),
    Column("created_at", DateTime),
    Column("resolved_at", DateTime),
)

settlements = Table(
    "settlements",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("payment_id", String(36), ForeignKey("payments.id")),
    Column("expected_amount", Integer, nullable=False),
    Column("actual_amount", Integer),
    Column("status", String(50), default="pending"),
    Column("calculated_at", DateTime, default=func.now()),
    Column("reconciled_at", DateTime),
    Column("trace_id", String(255)),
)

reconciliation_records = Table(
    "reconciliation_records",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("settlement_id", String(36), ForeignKey("settlements.id")),
    Column("expected_amount", Integer, nullable=False),
    Column("actual_amount", Integer),
    Column("difference", Integer),
    Column("status", String(50), default="pending"),
    Column("ai_investigation_id", String(36)),
    Column("evidence_summary", JSON, default="{}"),
    Column("trace_id", String(255)),
)

investigations = Table(
    "investigations",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("settlement_id", String(36)),
    Column("status", String(50), default="open"),
    Column("difference", Integer),
    Column("explanation", String),
    Column("confidence_score", Float),
    Column("recommended_action", String(100)),
    Column("start_time", Integer),
    Column("end_time", Integer),
    Column("trace_id", String(255)),
)

audit_log = Table(
    "audit_log",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("entity_type", String(50)),
    Column("entity_id", String(36)),
    Column("action", String(50)),
    Column("user_id", String(36)),
    Column("changes", JSON, default="{}"),
    Column("timestamp", DateTime, default=func.now()),
    Column("trace_id", String(255)),
)

offers = Table(
    "offers",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("name", String(255)),
    Column("type", String(50)),
    Column("value", Float),
    Column("conditions", JSON, default="{}"),
    Column("is_active", Boolean, default=True),
    Column("created_at", DateTime, default=func.now()),
)

product_intent_history = Table(
    "product_intent_history",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("customer_id", String(36), ForeignKey("customers.id")),
    Column("intent_data", JSON, nullable=False),
    Column("product_recommendation_id", String(36)),
    Column("created_at", DateTime, default=func.now()),
)


# ORM mappings (minimal - just enough for metadata.create_all)
# Customer ORM mapping
class Customer:
    pass


# Product ORM mapping
class Product:
    pass


# Order ORM mapping
class Order:
    pass


# Payment ORM mapping
class Payment:
    pass


# Fee ORM mapping
class Fee:
    pass


# Tax ORM mapping
class Tax:
    pass


# Refund ORM mapping
class Refund:
    pass


# Settlement ORM mapping
class Settlement:
    pass


# ReconciliationRecord ORM mapping
class ReconciliationRecord:
    pass


# Investigation ORM mapping
class Investigation:
    pass


# AuditLog ORM mapping
class AuditLog:
    pass


# Offer ORM mapping
class Offer:
    pass


# ProductIntentHistory ORM mapping
class ProductIntentHistory:
    pass
