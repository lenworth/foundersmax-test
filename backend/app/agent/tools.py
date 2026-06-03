"""Agent tools for CRM lookup and refund processing."""

from __future__ import annotations

import json
from typing import Any

from langchain_core.tools import tool

from app import database as db


@tool
def get_refund_policy() -> str:
    """Retrieve the full corporate refund policy document. Always consult this before making refund decisions."""
    return db.get_refund_policy()


@tool
def lookup_customer(email: str) -> str:
    """Look up a customer profile by email address. Returns customer info and order summaries."""
    customer = db.lookup_customer_by_email(email)
    if not customer:
        return json.dumps({"found": False, "message": f"No customer found for email: {email}"})

    summary = {
        "found": True,
        "customer_id": customer["customer_id"],
        "name": customer["name"],
        "email": customer["email"],
        "member_since": customer["member_since"],
        "refund_requests_90d": customer["refund_requests_90d"],
        "fraud_flags": customer.get("fraud_flags", []),
        "orders": [
            {
                "order_id": o["order_id"],
                "date": o["date"],
                "status": o["status"],
                "total": o["total"],
                "line_items": [
                    {
                        "line_item_id": li["line_item_id"],
                        "sku": li["sku"],
                        "name": li["name"],
                        "price": li["price"],
                        "final_sale": li.get("final_sale", False),
                        "refunded": li.get("refunded", False),
                    }
                    for li in o["line_items"]
                ],
            }
            for o in customer["orders"]
        ],
    }
    return json.dumps(summary, indent=2)


@tool
def lookup_order(order_id: str) -> str:
    """Look up a specific order by order ID. Returns full order details and customer info."""
    order, customer = db.lookup_order(order_id)
    if not order:
        return json.dumps({"found": False, "message": f"Order {order_id} not found"})

    result = {
        "found": True,
        "order": order,
        "customer": {
            "customer_id": customer["customer_id"],
            "name": customer["name"],
            "email": customer["email"],
            "fraud_flags": customer.get("fraud_flags", []),
            "refund_requests_90d": customer["refund_requests_90d"],
        },
    }
    return json.dumps(result, indent=2)


@tool
def validate_refund(order_id: str, line_item_ids: str, customer_email: str) -> str:
    """Validate whether a refund request is eligible per policy.

    Args:
        order_id: The order ID (e.g. ORD-10001)
        line_item_ids: Comma-separated line item IDs (e.g. LI-10001-1,LI-10001-2)
        customer_email: Customer email for identity verification
    """
    ids = [x.strip() for x in line_item_ids.split(",") if x.strip()]
    result = db.validate_refund_eligibility(order_id, ids, customer_email)
    return json.dumps(result, indent=2)


@tool
def process_refund(order_id: str, line_item_ids: str, amount: float, reason_code: str) -> str:
    """Process an approved refund. Only call after validate_refund confirms eligibility.

    Args:
        order_id: The order ID
        line_item_ids: Comma-separated line item IDs to refund
        amount: Exact refund amount from validation
        reason_code: One of DEFECTIVE, WRONG_ITEM, NOT_AS_DESCRIBED, CANCELLED_BEFORE_SHIP, DAMAGED_IN_SHIPPING
    """
    ids = [x.strip() for x in line_item_ids.split(",") if x.strip()]
    result = db.process_refund(order_id, ids, amount, reason_code)
    return json.dumps(result, indent=2)


ALL_TOOLS = [get_refund_policy, lookup_customer, lookup_order, validate_refund, process_refund]
