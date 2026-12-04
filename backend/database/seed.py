"""
database/seed.py — Populate the database with realistic enterprise data.

Run once at startup (or manually) to create demo data for:
  customers, services, employees, orders, payments, incidents
"""

import asyncio
import random
from datetime import datetime, timedelta

from sqlalchemy import text

from backend.database.connection import AsyncSessionLocal, init_db
from backend.database.models import (
    Customer, Employee, Service, Order, Payment, Incident
)


# ── Seed helpers ──────────────────────────────────────────────────────────────

def _days_ago(n: int) -> datetime:
    return datetime.utcnow() - timedelta(days=n)


def _hours_ago(n: int) -> datetime:
    return datetime.utcnow() - timedelta(hours=n)


# ── Sample data ───────────────────────────────────────────────────────────────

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

CUSTOMERS = [
    {"customer_code": "CUST-001", "name": "TechCorp India Ltd",       "email": "ops@techcorp.in",      "segment": "ENTERPRISE", "region": "APAC"},
    {"customer_code": "CUST-002", "name": "Retail Bazaar Pvt Ltd",    "email": "finance@rbazaar.com",  "segment": "SMB",        "region": "APAC"},
    {"customer_code": "CUST-003", "name": "GlobalShip Logistics",     "email": "payments@globalship.io","segment": "ENTERPRISE", "region": "EMEA"},
    {"customer_code": "CUST-004", "name": "FinServe Solutions",       "email": "admin@finserve.co",    "segment": "ENTERPRISE", "region": "NA"},
    {"customer_code": "CUST-005", "name": "QuickMart Online",         "email": "billing@quickmart.in", "segment": "RETAIL",     "region": "APAC"},
    {"customer_code": "CUST-006", "name": "MediHealth Systems",       "email": "ops@medihealth.com",   "segment": "SMB",        "region": "APAC"},
    {"customer_code": "CUST-007", "name": "EduLearn Platform",        "email": "finance@edulearn.io",  "segment": "SMB",        "region": "APAC"},
    {"customer_code": "CUST-008", "name": "AutoDrive Corp",           "email": "payments@autodrive.in","segment": "ENTERPRISE", "region": "APAC"},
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
        "title": "Payment Processing Service Degradation",
        "description": "Increased payment failure rates observed. ~37% of transactions failing.",
        "severity": "P1",
        "status": "INVESTIGATING",
        "assigned_team": "Payments Engineering",
        "root_cause": None,
    },
    {
        "incident_id": "INC-2024-002",
        "title": "Fraud Detection Latency Spike",
        "description": "Fraud service response time increased from 50ms to 2000ms affecting payment flow.",
        "severity": "P2",
        "status": "INVESTIGATING",
        "assigned_team": "Risk Engineering",
        "root_cause": None,
    },
    {
        "incident_id": "INC-2023-087",
        "title": "Auth Service Outage - Token Expiry Bug",
        "description": "JWT token refresh endpoint returned 500 errors for 45 minutes.",
        "severity": "P1",
        "status": "RESOLVED",
        "assigned_team": "Identity Team",
        "root_cause": "Memory leak in token cache layer caused OOM on auth-service pod-3.",
        "resolution": "Rolled back to v2.3.1. Memory limit increased. Hotfix deployed in v2.3.2.",
    },
]


async def seed_database() -> None:
    """Insert all demo data into the database if tables are empty."""
    async with AsyncSessionLocal() as session:
        # Check if already seeded
        result = await session.execute(text("SELECT COUNT(*) FROM services"))
        count = result.scalar()
        if count and count > 0:
            print("✓ Database already seeded, skipping.")
            return

        print("⏳ Seeding database...")

        # Services
        service_objs = []
        for s in SERVICES:
            svc = Service(**s)
            session.add(svc)
            service_objs.append(svc)
        await session.flush()

        # Employees
        for e in EMPLOYEES:
            session.add(Employee(**e))

        # Customers
        customer_objs = []
        for c in CUSTOMERS:
            cust = Customer(**c)
            session.add(cust)
            customer_objs.append(cust)
        await session.flush()

        # Orders + Payments (realistic historical data)
        methods = ["CARD", "UPI", "NETBANKING", "WALLET"]
        gateways = ["STRIPE", "RAZORPAY", "PAYPAL"]
        failure_reasons = [
            "INSUFFICIENT_FUNDS",
            "FRAUD_DETECTION_BLOCK",
            "GATEWAY_TIMEOUT",
            "NETWORK_ERROR",
            "CARD_DECLINED",
        ]
        failure_codes = ["E1001", "E1002", "E1003", "E1004", "E1005"]

        pay_svc = next(s for s in service_objs if s.service_code == "SVC-PAY")

        order_num = 10000
        pay_ref = 20000
        # Historical: mostly successful
        for day_offset in range(30, 1, -1):
            n_orders = random.randint(40, 80)
            for _ in range(n_orders):
                cust = random.choice(customer_objs)
                order_num += 1
                amt = round(random.uniform(50, 5000), 2)
                # 5% failure rate historically
                status = "FAILED" if random.random() < 0.05 else "COMPLETED"
                order = Order(
                    order_number=f"ORD-{order_num}",
                    customer_id=cust.id,
                    service_id=pay_svc.id,
                    amount=amt,
                    status=status,
                    created_at=_days_ago(day_offset),
                    completed_at=_days_ago(day_offset) if status == "COMPLETED" else None,
                )
                session.add(order)
                await session.flush()

                pay_ref += 1
                payment = Payment(
                    payment_ref=f"PAY-{pay_ref}",
                    order_id=order.id,
                    customer_id=cust.id,
                    amount=amt,
                    method=random.choice(methods),
                    gateway=random.choice(gateways),
                    status="SUCCESS" if status == "COMPLETED" else "FAILED",
                    failure_reason=random.choice(failure_reasons) if status == "FAILED" else None,
                    failure_code=random.choice(failure_codes) if status == "FAILED" else None,
                    created_at=_days_ago(day_offset),
                    processed_at=_days_ago(day_offset) if status == "COMPLETED" else None,
                )
                session.add(payment)

        # Today: elevated failure rate (37%) to simulate active incident
        for _ in range(150):
            cust = random.choice(customer_objs)
            order_num += 1
            amt = round(random.uniform(50, 5000), 2)
            status = "FAILED" if random.random() < 0.37 else "COMPLETED"
            order = Order(
                order_number=f"ORD-{order_num}",
                customer_id=cust.id,
                service_id=pay_svc.id,
                amount=amt,
                status=status,
                created_at=_hours_ago(random.randint(0, 23)),
                completed_at=datetime.utcnow() if status == "COMPLETED" else None,
            )
            session.add(order)
            await session.flush()

            pay_ref += 1
            payment = Payment(
                payment_ref=f"PAY-{pay_ref}",
                order_id=order.id,
                customer_id=cust.id,
                amount=amt,
                method=random.choice(methods),
                gateway=random.choice(gateways),
                status="SUCCESS" if status == "COMPLETED" else "FAILED",
                failure_reason="FRAUD_DETECTION_BLOCK" if status == "FAILED" else None,
                failure_code="E1002" if status == "FAILED" else None,
                created_at=_hours_ago(random.randint(0, 23)),
                processed_at=datetime.utcnow() if status == "COMPLETED" else None,
            )
            session.add(payment)

        # Incidents
        for i_data in INCIDENTS_DATA:
            svc = next(
                (s for s in service_objs if "Payment" in i_data["title"] and s.service_code == "SVC-PAY"),
                service_objs[0],
            )
            inc = Incident(service_id=svc.id, **i_data)
            session.add(inc)

        await session.commit()
        print("✓ Database seeded successfully.")


if __name__ == "__main__":
    asyncio.run(init_db())
    asyncio.run(seed_database())
