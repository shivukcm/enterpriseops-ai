"""
database/seed.py — Populate the database with enterprise data.

Transactional data (customers, orders, payments) is ingested from the
Olist Brazilian E-Commerce CSV datasets located under data/transactions/.
Services, employees, and incidents are kept as explicitly-labeled synthetic
demo data for incident investigation workflows.

Run once at startup (or manually) to create demo data.
"""

import asyncio
from datetime import datetime
from pathlib import Path

import pandas as pd
from sqlalchemy import text

from backend.database.connection import AsyncSessionLocal, init_db
from backend.database.models import (
    Customer, Employee, Order, Payment, Service, Incident
)

# ── Paths ─────────────────────────────────────────────────────────────────────

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "transactions"

OLIST_CUSTOMERS_CSV = DATA_DIR / "olist_customers_dataset.csv"
OLIST_ORDERS_CSV = DATA_DIR / "olist_orders_dataset.csv"
OLIST_ORDER_PAYMENTS_CSV = DATA_DIR / "olist_order_payments_dataset.csv"
OLIST_ORDER_ITEMS_CSV = DATA_DIR / "olist_order_items_dataset.csv"
OLIST_PRODUCTS_CSV = DATA_DIR / "olist_products_dataset.csv"
OLIST_CATEGORY_TRANSLATION_CSV = DATA_DIR / "product_category_name_translation.csv"

BATCH_SIZE = 5000

# ── Synthetic (mock) reference data ───────────────────────────────────────────

SERVICES = [
    {
        "service_code": "SVC-PAY",
        "name": "Payment Processing Service",
        "description": "Core payment gateway integration handling card, UPI and wallet transactions.",
        "category": "PAYMENT",
        "owner_team": "Payments Engineering",
        "sla_uptime_pct": 99.95,
        "current_status": "DEGRADED",
        "dependencies": ["SVC-AUTH", "SVC-FRAUD"],
    },
    {
        "service_code": "SVC-AUTH",
        "name": "Authentication Service",
        "description": "OAuth2-based authentication and session management for all enterprise services.",
        "category": "AUTH",
        "owner_team": "Identity Team",
        "sla_uptime_pct": 99.99,
        "current_status": "OPERATIONAL",
        "dependencies": [],
    },
    {
        "service_code": "SVC-FRAUD",
        "name": "Fraud Detection Service",
        "description": "Real-time ML-based fraud scoring for transactions.",
        "category": "RISK",
        "owner_team": "Risk Engineering",
        "sla_uptime_pct": 99.9,
        "current_status": "DEGRADED",
        "dependencies": ["SVC-AUTH"],
    },
    {
        "service_code": "SVC-NOTIF",
        "name": "Notification Service",
        "description": "Email, SMS and push notification delivery.",
        "category": "NOTIFICATION",
        "owner_team": "Platform Team",
        "sla_uptime_pct": 99.5,
        "current_status": "OPERATIONAL",
        "dependencies": [],
    },
    {
        "service_code": "SVC-ORDER",
        "name": "Order Management Service",
        "description": "Order lifecycle management from creation to fulfillment.",
        "category": "COMMERCE",
        "owner_team": "Commerce Engineering",
        "sla_uptime_pct": 99.9,
        "current_status": "OPERATIONAL",
        "dependencies": ["SVC-PAY", "SVC-NOTIF"],
    },
    {
        "service_code": "SVC-REPORT",
        "name": "Reporting & Analytics Service",
        "description": "Business intelligence dashboards and operational reports.",
        "category": "ANALYTICS",
        "owner_team": "Data Engineering",
        "sla_uptime_pct": 99.0,
        "current_status": "OPERATIONAL",
        "dependencies": [],
    },
]

EMPLOYEES = [
    {"employee_id": "EMP-001", "name": "Priya Sharma",    "email": "priya.sharma@enterprise.com",    "department": "Engineering", "role": "SRE Lead",             "team": "Payments Engineering"},
    {"employee_id": "EMP-002", "name": "Rahul Verma",     "email": "rahul.verma@enterprise.com",     "department": "Engineering", "role": "Backend Engineer",      "team": "Identity Team"},
    {"employee_id": "EMP-003", "name": "Ananya Singh",    "email": "ananya.singh@enterprise.com",    "department": "Operations",  "role": "Ops Analyst",           "team": "NOC"},
    {"employee_id": "EMP-004", "name": "Kiran Patel",     "email": "kiran.patel@enterprise.com",     "department": "Engineering", "role": "Data Engineer",         "team": "Data Engineering"},
    {"employee_id": "EMP-005", "name": "Sneha Reddy",     "email": "sneha.reddy@enterprise.com",     "department": "Risk",        "role": "Risk Analyst",          "team": "Risk Engineering"},
    {"employee_id": "EMP-006", "name": "Aditya Kumar",    "email": "aditya.kumar@enterprise.com",    "department": "Platform",    "role": "Platform Engineer",     "team": "Platform Team"},
]

INCIDENTS_DATA = [
    {
        "incident_id": "INC-2024-001",
        "title": "Payment Processing Service Degradation (SYNTHETIC)",
        "description": "Increased payment failure rates observed. ~37% of transactions failing.",
        "severity": "P1",
        "status": "INVESTIGATING",
        "assigned_team": "Payments Engineering",
        "root_cause": None,
    },
    {
        "incident_id": "INC-2024-002",
        "title": "Fraud Detection Latency Spike (SYNTHETIC)",
        "description": "Fraud service response time increased from 50ms to 2000ms affecting payment flow.",
        "severity": "P2",
        "status": "INVESTIGATING",
        "assigned_team": "Risk Engineering",
        "root_cause": None,
    },
    {
        "incident_id": "INC-2023-087",
        "title": "Auth Service Outage - Token Expiry Bug (SYNTHETIC)",
        "description": "JWT token refresh endpoint returned 500 errors for 45 minutes.",
        "severity": "P1",
        "status": "RESOLVED",
        "assigned_team": "Identity Team",
        "root_cause": "Memory leak in token cache layer caused OOM on auth-service pod-3.",
        "resolution": "Rolled back to v2.3.1. Memory limit increased. Hotfix deployed in v2.3.2.",
    },
]

# ── Olist → schema mapping helpers ────────────────────────────────────────────

PAYMENT_TYPE_TO_METHOD = {
    "credit_card": "CARD",
    "debit_card": "CARD",
    "boleto": "NETBANKING",
    "voucher": "WALLET",
    "online_debit": "CARD",
}

PAYMENT_STATUS_MAP = {
    "credit_card": "SUCCESS",
    "debit_card": "SUCCESS",
    "boleto": "SUCCESS",
    "voucher": "SUCCESS",
    "online_debit": "SUCCESS",
    "not_defined": "FAILED",
}

ORDER_STATUS_MAP = {
    "delivered": "COMPLETED",
    "shipped": "COMPLETED",
    "invoiced": "COMPLETED",
    "processing": "PENDING",
    "approved": "PENDING",
    "created": "PENDING",
    "canceled": "FAILED",
    "unavailable": "FAILED",
    "not_defined": "FAILED",
}

GATEWAYS = ["STRIPE", "RAZORPAY", "PAYPAL"]


def _clean_customers(df: pd.DataFrame) -> pd.DataFrame:
    """Clean and deduplicate Olist customers."""
    df = df.drop_duplicates(subset=["customer_id"]).copy()
    df["customer_id"] = df["customer_id"].astype(str).str.strip()
    df["customer_unique_id"] = df["customer_unique_id"].astype(str).str.strip()
    df["customer_city"] = df["customer_city"].astype(str).str.strip().str.title()
    df["customer_state"] = df["customer_state"].astype(str).str.strip().str.upper()
    df["customer_zip_code_prefix"] = df["customer_zip_code_prefix"].astype(str).str.strip()
    df = df.dropna(subset=["customer_id", "customer_unique_id"])
    df = df[df["customer_id"] != ""]
    df = df[df["customer_unique_id"] != ""]
    return df


def _clean_orders(df: pd.DataFrame) -> pd.DataFrame:
    """Clean and deduplicate Olist orders."""
    df = df.drop_duplicates(subset=["order_id"]).copy()
    df["order_id"] = df["order_id"].astype(str).str.strip()
    df["customer_id"] = df["customer_id"].astype(str).str.strip()
    df["order_status"] = df["order_status"].astype(str).str.strip().str.lower()
    ts_cols = [
        "order_purchase_timestamp", "order_approved_at",
        "order_delivered_carrier_date", "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]
    for col in ts_cols:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    df = df.dropna(subset=["order_id", "customer_id", "order_purchase_timestamp"])
    df = df[df["order_id"] != ""]
    df = df[df["customer_id"] != ""]
    return df


def _clean_payments(df: pd.DataFrame) -> pd.DataFrame:
    """Clean and deduplicate Olist order payments."""
    df = df.drop_duplicates(subset=["order_id", "payment_sequential"]).copy()
    df["order_id"] = df["order_id"].astype(str).str.strip()
    df["payment_type"] = df["payment_type"].astype(str).str.strip().str.lower()
    df["payment_value"] = pd.to_numeric(df["payment_value"], errors="coerce")
    df["payment_installments"] = pd.to_numeric(df["payment_installments"], errors="coerce").fillna(1).astype(int)
    df["payment_sequential"] = pd.to_numeric(df["payment_sequential"], errors="coerce").fillna(1).astype(int)
    df = df.dropna(subset=["order_id", "payment_value"])
    df = df[df["order_id"] != ""]
    df = df[df["payment_value"] > 0]
    return df


def _segment_for_state(state: str) -> str:
    enterprise_states = {"SP", "RJ", "MG", "RS", "PR"}
    if state in enterprise_states:
        return "ENTERPRISE"
    return "SMB"


async def _ingest_olist_customers(session, customers_df: pd.DataFrame) -> dict:
    inserted = 0
    skipped = 0
    id_map = {}

    batch = []
    for _, row in customers_df.iterrows():
        cust = Customer(
            customer_code=row["customer_id"],
            name=row["customer_unique_id"],
            email=f"{row['customer_unique_id']}@olist.example.com",
            phone=None,
            segment=_segment_for_state(row["customer_state"]),
            region=row["customer_state"],
            is_active=True,
        )
        batch.append(cust)

        if len(batch) >= BATCH_SIZE:
            try:
                session.add_all(batch)
                await session.flush()
                for obj in batch:
                    id_map[obj.customer_code] = obj.id
                    inserted += 1
                batch = []
            except Exception:
                await session.rollback()
                skipped += len(batch)
                batch = []

    if batch:
        try:
            session.add_all(batch)
            await session.flush()
            for obj in batch:
                id_map[obj.customer_code] = obj.id
                inserted += 1
        except Exception:
            await session.rollback()
            skipped += len(batch)

    return {"inserted": inserted, "skipped": skipped, "id_map": id_map}


async def _ingest_olist_orders(session, orders_df: pd.DataFrame, cust_id_map: dict, service_id: int) -> dict:
    inserted = 0
    skipped = 0
    id_map = {}

    orders_df = orders_df[orders_df["customer_id"].isin(cust_id_map.keys())].copy()

    batch = []
    for _, row in orders_df.iterrows():
        status = ORDER_STATUS_MAP.get(row["order_status"], "PENDING")
        completed_at = row["order_delivered_customer_date"] if status == "COMPLETED" else None
        if pd.isna(completed_at) and status == "COMPLETED":
            completed_at = row["order_estimated_delivery_date"]

        order = Order(
            order_number=row["order_id"],
            customer_id=cust_id_map[row["customer_id"]],
            service_id=service_id,
            amount=0.0,
            currency="BRL",
            status=status,
            created_at=row["order_purchase_timestamp"] if pd.notna(row["order_purchase_timestamp"]) else datetime.utcnow(),
            completed_at=completed_at if pd.notna(completed_at) else None,
        )
        batch.append(order)

        if len(batch) >= BATCH_SIZE:
            try:
                session.add_all(batch)
                await session.flush()
                for obj in batch:
                    id_map[obj.order_number] = obj.id
                    inserted += 1
                batch = []
            except Exception:
                await session.rollback()
                skipped += len(batch)
                batch = []

    if batch:
        try:
            session.add_all(batch)
            await session.flush()
            for obj in batch:
                id_map[obj.order_number] = obj.id
                inserted += 1
        except Exception:
            await session.rollback()
            skipped += len(batch)

    return {"inserted": inserted, "skipped": skipped, "id_map": id_map}


async def _ingest_olist_payments(session, payments_df: pd.DataFrame, order_id_map: dict) -> dict:
    inserted = 0
    skipped = 0

    payments_df = payments_df[payments_df["order_id"].isin(order_id_map.keys())].copy()

    GATEWAYS = ["STRIPE", "RAZORPAY", "PAYPAL"]
    PAYMENT_TYPE_TO_METHOD = {
        "credit_card": "CARD",
        "debit_card": "CARD",
        "boleto": "NETBANKING",
        "voucher": "WALLET",
        "online_debit": "CARD",
    }
    PAYMENT_STATUS_MAP = {
        "credit_card": "SUCCESS",
        "debit_card": "SUCCESS",
        "boleto": "SUCCESS",
        "voucher": "SUCCESS",
        "online_debit": "SUCCESS",
        "not_defined": "FAILED",
    }

    batch = []
    for _, row in payments_df.iterrows():
        order_db_id = order_id_map[row["order_id"]]
        method = PAYMENT_TYPE_TO_METHOD.get(row["payment_type"], "CARD")
        gateway = GATEWAYS[(hash(row["order_id"]) % len(GATEWAYS))]
        status = PAYMENT_STATUS_MAP.get(row["payment_type"], "FAILED")

        payment = Payment(
            payment_ref=f"OLIST-{row['order_id']}-{int(row['payment_sequential'])}",
            order_id=order_db_id,
            customer_id=0,
            amount=float(row["payment_value"]),
            currency="BRL",
            method=method,
            gateway=gateway,
            status=status,
            failure_reason=None,
            failure_code=None,
            created_at=datetime.utcnow(),
            processed_at=datetime.utcnow() if status == "SUCCESS" else None,
        )
        batch.append(payment)

        if len(batch) >= BATCH_SIZE:
            try:
                session.add_all(batch)
                await session.flush()
                for obj in batch:
                    res = await session.execute(
                        text("SELECT customer_id FROM orders WHERE id = :oid"),
                        {"oid": obj.order_id},
                    )
                    row_db = res.fetchone()
                    if row_db:
                        obj.customer_id = row_db[0]
                        inserted += 1
                    else:
                        skipped += 1
                batch = []
            except Exception:
                await session.rollback()
                skipped += len(batch)
                batch = []

    if batch:
        try:
            session.add_all(batch)
            await session.flush()
            for obj in batch:
                res = await session.execute(
                    text("SELECT customer_id FROM orders WHERE id = :oid"),
                    {"oid": obj.order_id},
                )
                row_db = res.fetchone()
                if row_db:
                    obj.customer_id = row_db[0]
                    inserted += 1
                else:
                    skipped += 1
        except Exception:
            await session.rollback()
            skipped += len(batch)

    return {"inserted": inserted, "skipped": skipped}


async def seed_database() -> None:
    async with AsyncSessionLocal() as session:
        result = await session.execute(text("SELECT COUNT(*) FROM orders"))
        count = result.scalar()
        if count and count > 0:
            print("✓ Database already seeded, skipping.")
            return

        print("⏳ Seeding database with Olist transactional data + synthetic reference data...")

        service_objs = []
        for s in SERVICES:
            svc = Service(**s)
            session.add(svc)
            service_objs.append(svc)
        await session.flush()
        pay_svc = next(s for s in service_objs if s.service_code == "SVC-PAY")
        print(f"  ✓ Services: {len(service_objs)} inserted")

        for e in EMPLOYEES:
            session.add(Employee(**e))
        await session.flush()
        print(f"  ✓ Employees: {len(EMPLOYEES)} inserted (synthetic)")

        if not OLIST_CUSTOMERS_CSV.exists():
            raise FileNotFoundError(f"Olist customers CSV not found: {OLIST_CUSTOMERS_CSV}")
        customers_df = pd.read_csv(OLIST_CUSTOMERS_CSV)
        customers_df = _clean_customers(customers_df)
        print(f"  ℹ Olist customers after cleaning: {len(customers_df)}")
        cust_result = await _ingest_olist_customers(session, customers_df)
        await session.commit()
        print(
            f"  ✓ Customers: {cust_result['inserted']} inserted, "
            f"{cust_result['skipped']} skipped (Olist)"
        )

        if not OLIST_ORDERS_CSV.exists():
            raise FileNotFoundError(f"Olist orders CSV not found: {OLIST_ORDERS_CSV}")
        orders_df = pd.read_csv(OLIST_ORDERS_CSV)
        orders_df = _clean_orders(orders_df)
        print(f"  ℹ Olist orders after cleaning: {len(orders_df)}")
        order_result = await _ingest_olist_orders(session, orders_df, cust_result["id_map"], pay_svc.id)
        await session.commit()
        print(
            f"  ✓ Orders: {order_result['inserted']} inserted, "
            f"{order_result['skipped']} skipped (Olist)"
        )

        if not OLIST_ORDER_PAYMENTS_CSV.exists():
            raise FileNotFoundError(f"Olist order payments CSV not found: {OLIST_ORDER_PAYMENTS_CSV}")
        payments_df = pd.read_csv(OLIST_ORDER_PAYMENTS_CSV)
        payments_df = _clean_payments(payments_df)
        print(f"  ℹ Olist payments after cleaning: {len(payments_df)}")
        pay_result = await _ingest_olist_payments(session, payments_df, order_result["id_map"])
        await session.commit()
        print(
            f"  ✓ Payments: {pay_result['inserted']} inserted, "
            f"{pay_result['skipped']} skipped (Olist)"
        )

        for i_data in INCIDENTS_DATA:
            svc = next(
                (s for s in service_objs if "Payment" in i_data["title"] and s.service_code == "SVC-PAY"),
                service_objs[0],
            )
            inc = Incident(service_id=svc.id, **i_data)
            session.add(inc)
        await session.commit()
        print(f"  ✓ Incidents: {len(INCIDENTS_DATA)} inserted (synthetic, labeled)")

        total_inserted = (
            cust_result["inserted"]
            + order_result["inserted"]
            + pay_result["inserted"]
        )
        total_skipped = (
            cust_result["skipped"]
            + order_result["skipped"]
            + pay_result["skipped"]
        )
        print("✓ Database seeded successfully.")
        print(f"    Transactional records inserted: {total_inserted}")
        print(f"    Transactional records skipped:  {total_skipped}")


if __name__ == "__main__":
    asyncio.run(init_db())
    asyncio.run(seed_database())
