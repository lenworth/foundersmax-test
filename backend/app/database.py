"""CRM database access layer."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CUSTOMERS_FILE = DATA_DIR / "customers.json"
POLICY_FILE = DATA_DIR / "refund_policy.md"

REFUND_WINDOW_DAYS = 30
HIGH_REFUND_THRESHOLD = 3
ESCALATION_AMOUNT = 500.0


def _load_customers() -> dict[str, Any]:
    with open(CUSTOMERS_FILE) as f:
        return json.load(f)


def _save_customers(data: dict[str, Any]) -> None:
    with open(CUSTOMERS_FILE, "w") as f:
        json.dump(data, f, indent=2)


def get_refund_policy() -> str:
    return POLICY_FILE.read_text()


def lookup_customer_by_email(email: str) -> dict[str, Any] | None:
    data = _load_customers()
    email_lower = email.strip().lower()
    for customer in data["customers"]:
        if customer["email"].lower() == email_lower:
            return customer
    return None


def lookup_order(order_id: str) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Return (order, customer) tuple."""
    data = _load_customers()
    for customer in data["customers"]:
        for order in customer["orders"]:
            if order["order_id"] == order_id:
                return order, customer
    return None, None


def validate_refund_eligibility(
    order_id: str,
    line_item_ids: list[str],
    customer_email: str,
) -> dict[str, Any]:
    """Validate refund request against policy rules. Returns structured result."""
    order, customer = lookup_order(order_id)
    checks: list[dict[str, Any]] = []

    if not order or not customer:
        return {
            "eligible": False,
            "requires_escalation": False,
            "refund_amount": 0.0,
            "checks": [{"rule": "order_lookup", "passed": False, "message": "Order not found"}],
            "policy_sections": [],
        }

    checks.append({"rule": "order_lookup", "passed": True, "message": f"Order {order_id} found"})

    # Email verification
    email_match = customer["email"].lower() == customer_email.strip().lower()
    checks.append({
        "rule": "email_verification",
        "passed": email_match,
        "message": "Email matches order" if email_match else "Email does NOT match order owner",
    })

    # Chargeback check
    chargeback = order.get("chargeback", False)
    checks.append({
        "rule": "chargeback_check",
        "passed": not chargeback,
        "message": "No chargeback on file" if not chargeback else "Chargeback filed — deny automated refund",
    })

    # High refund rate
    high_rate = customer.get("refund_requests_90d", 0) >= HIGH_REFUND_THRESHOLD
    checks.append({
        "rule": "fraud_high_refund_rate",
        "passed": not high_rate,
        "message": f"Refund requests (90d): {customer.get('refund_requests_90d', 0)}"
        + (" — exceeds threshold" if high_rate else " — within limit"),
    })

    # Order status
    status = order.get("status", "")
    already_refunded = status == "refunded"
    checks.append({
        "rule": "order_status",
        "passed": not already_refunded,
        "message": f"Order status: {status}"
        + (" — already refunded" if already_refunded else ""),
    })

    # 30-day window
    order_date = datetime.strptime(order["date"], "%Y-%m-%d")
    days_old = (datetime.now() - order_date).days
    within_window = days_old <= REFUND_WINDOW_DAYS
    checks.append({
        "rule": "refund_window",
        "passed": within_window or status == "processing",
        "message": f"Order is {days_old} days old (limit: {REFUND_WINDOW_DAYS} days)",
    })

    # Line item validation
    refund_amount = 0.0
    policy_sections: list[str] = []
    line_items_map = {li["line_item_id"]: li for li in order["line_items"]}

    for lid in line_item_ids:
        li = line_items_map.get(lid)
        if not li:
            checks.append({
                "rule": f"line_item_{lid}",
                "passed": False,
                "message": f"Line item {lid} not found on order",
            })
            continue

        if li.get("refunded"):
            checks.append({
                "rule": f"line_item_{lid}_already_refunded",
                "passed": False,
                "message": f"{li['name']} already refunded",
            })
            policy_sections.append("Section 4: Already Refunded")
            continue

        if li.get("final_sale") or li["sku"].startswith("CLR-"):
            checks.append({
                "rule": f"line_item_{lid}_final_sale",
                "passed": False,
                "message": f"{li['name']} is FINAL SALE — non-refundable",
            })
            policy_sections.append("Section 2: Non-Refundable Items (FINAL SALE)")
            continue

        checks.append({
            "rule": f"line_item_{lid}",
            "passed": True,
            "message": f"{li['name']} (${li['price']:.2f}) eligible for review",
        })
        refund_amount += li["price"]

    requires_escalation = refund_amount > ESCALATION_AMOUNT
    if requires_escalation:
        checks.append({
            "rule": "escalation_threshold",
            "passed": False,
            "message": f"Refund amount ${refund_amount:.2f} exceeds ${ESCALATION_AMOUNT:.2f} — requires human escalation",
        })
        policy_sections.append("Section 3: Refund Amount Limits")

    all_passed = all(c["passed"] for c in checks)
    eligible = all_passed and refund_amount > 0

    return {
        "eligible": eligible,
        "requires_escalation": requires_escalation,
        "refund_amount": round(refund_amount, 2),
        "checks": checks,
        "policy_sections": list(set(policy_sections)),
        "customer_id": customer["customer_id"],
        "order_status": status,
    }


def process_refund(
    order_id: str,
    line_item_ids: list[str],
    amount: float,
    reason_code: str,
) -> dict[str, Any]:
    """Process an approved refund and update CRM."""
    if reason_code == "GOODWILL":
        return {
            "success": False,
            "message": "GOODWILL reason code requires human approval — agent cannot use",
        }

    data = _load_customers()
    for customer in data["customers"]:
        for order in customer["orders"]:
            if order["order_id"] == order_id:
                line_map = {li["line_item_id"]: li for li in order["line_items"]}
                for lid in line_item_ids:
                    if lid not in line_map:
                        return {"success": False, "message": f"Line item {lid} not found"}
                    if line_map[lid].get("refunded"):
                        return {"success": False, "message": f"Line item {lid} already refunded"}

                for lid in line_item_ids:
                    line_map[lid]["refunded"] = True

                all_refunded = all(li.get("refunded") for li in order["line_items"])
                if all_refunded:
                    order["status"] = "refunded"

                customer["refund_requests_90d"] = customer.get("refund_requests_90d", 0) + 1
                _save_customers(data)

                return {
                    "success": True,
                    "refund_id": f"REF-{order_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    "amount": amount,
                    "reason_code": reason_code,
                    "message": f"Refund of ${amount:.2f} processed. Expected in 5-7 business days.",
                }

    return {"success": False, "message": "Order not found"}


def list_customers_summary() -> list[dict[str, Any]]:
    data = _load_customers()
    return [
        {
            "customer_id": c["customer_id"],
            "name": c["name"],
            "email": c["email"],
            "order_count": len(c["orders"]),
        }
        for c in data["customers"]
    ]
