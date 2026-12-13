"""Checks the cancellation / refund / warranty rules with a throwaway database.   Run: python test_rules.py"""
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

os.environ["SHOPEASE_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")   # must be set before importing db

import db
import tools

EMAIL = "test@example.com"
TODAY = date.today()
CHARGER = ("P06", "Phone Charger 65W", 6)      # 6-month warranty
LAPTOP = ("P07", "Laptop 14in", 24)            # 24-month warranty


def add_order(order_id, status="delivered", payment="paid", delivered_days_ago=None, total=50.0, items=(CHARGER,)):
    delivered = str(TODAY - timedelta(days=delivered_days_ago)) if delivered_days_ago is not None else None
    with db.transaction() as conn:
        conn.execute("INSERT INTO orders (order_id, customer_id, total, order_date, status, delivered_date, "
                     "payment_status) VALUES (?, 'C1', ?, ?, ?, ?, ?)",
                     (order_id, total, str(TODAY - timedelta(days=400)), status, delivered, payment))
        for pid, name, months in items:
            conn.execute("INSERT INTO order_items (order_id, product_id, name, price, qty, warranty_months) "
                         "VALUES (?, ?, ?, 10, 1, ?)", (order_id, pid, name, months))


def count(table):
    return db.query_one(f"SELECT COUNT(*) AS n FROM {table}")["n"]


def order_row(order_id):
    return db.query_one("SELECT * FROM orders WHERE order_id = ?", (order_id,))


def check(label, actual, expected):
    assert actual == expected, f"{label}: expected {expected!r}, got {actual!r}"


def test_cancellation():
    add_order("C-PROC", "processing")
    add_order("C-SHIP", "shipped")
    add_order("C-DELIV", "delivered", delivered_days_ago=3)
    add_order("C-RET", "returned", "refunded", delivered_days_ago=20)
    add_order("C-CANC", "cancelled", "refunded")
    add_order("C-FAIL", "processing", "failed")
    add_order("C-HASREFUND", "processing", "refunded")

    for oid, code in [("C-SHIP", "not_cancellable"), ("C-DELIV", "not_cancellable"), ("C-RET", "not_cancellable"),
                      ("C-CANC", "already_cancelled"), ("C-HASREFUND", "already_refunded")]:
        result = tools.cancel_order(oid, EMAIL)
        check(f"cancel {oid}", result.get("reason_code"), code)
    assert order_row("C-SHIP")["status"] == "shipped" and order_row("C-DELIV")["status"] == "delivered"

    result = tools.cancel_order("C-FAIL", EMAIL)                     # payment failed: nothing to do
    assert result.get("no_action_needed") and order_row("C-FAIL")["status"] == "processing"

    check("cancel processing", tools.cancel_order("C-PROC", EMAIL).get("success"), True)
    row = order_row("C-PROC")
    check("cancelled order", (row["status"], row["payment_status"]), ("cancelled", "refunded"))
    check("cancel again", tools.cancel_order("C-PROC", EMAIL)["reason_code"], "already_cancelled")
    check("cancellation rows", count("cancellations"), 1)
    print("cancellation rules: OK")


def test_refunds():
    add_order("R-OK", delivered_days_ago=5)
    add_order("R-RET", "returned", "refunded", delivered_days_ago=20)
    add_order("R-CANC", "cancelled", "refunded")
    add_order("R-PROC", "processing")
    add_order("R-SHIP", "shipped")
    add_order("R-FAIL", "processing", "failed")
    add_order("R-OLD", delivered_days_ago=45)
    add_order("R-BIG", delivered_days_ago=5, total=500.0)

    for oid, code in [("R-RET", "already_refunded"), ("R-CANC", "already_refunded"),
                      ("R-PROC", "not_delivered"), ("R-SHIP", "not_delivered"), ("R-FAIL", "payment_failed"),
                      ("R-OLD", "outside_return_window"), ("R-BIG", "approval_required"), ("R-OK", "eligible")]:
        check(f"eligibility {oid}", tools.check_refund_eligibility(oid, EMAIL)["reason_code"], code)
    assert not tools.check_refund_eligibility("R-FAIL", EMAIL)["requires_human"]   # not applicable, not escalated

    for oid in ("R-RET", "R-CANC", "R-PROC", "R-SHIP", "R-FAIL", "R-OLD", "R-BIG"):
        assert "error" in tools.issue_refund(oid, EMAIL, order_row(oid)["total"]), oid
    assert count("refunds") == 0

    check("refund delivered", tools.issue_refund("R-OK", EMAIL, 50.0).get("success"), True)
    row = order_row("R-OK")
    check("refunded order", (row["status"], row["payment_status"]), ("returned", "refunded"))
    check("duplicate refund", tools.issue_refund("R-OK", EMAIL, 50.0)["reason_code"], "already_refunded")
    check("refund rows", count("refunds"), 1)
    print("refund rules: OK")


def test_warranty():
    add_order("W-MULTI", delivered_days_ago=300, items=(CHARGER, LAPTOP))   # ~10 months: charger expired, laptop valid
    add_order("W-ONE", delivered_days_ago=100)                              # charger, ~3 months: valid
    add_order("W-OLD", delivered_days_ago=300)                              # charger, ~10 months: expired
    add_order("W-PROC", "processing")
    add_order("W-SHIP", "shipped")
    add_order("W-CANC", "cancelled", "refunded")
    add_order("W-RET", "returned", "refunded", delivered_days_ago=20)

    for oid in ("W-PROC", "W-SHIP", "W-CANC", "W-RET"):
        check(f"warranty {oid}", tools.claim_warranty(oid, EMAIL)["reason_code"], "not_delivered")
    check("expired", tools.claim_warranty("W-OLD", EMAIL)["reason_code"], "warranty_expired")
    check("per-product expiry", tools.claim_warranty("W-MULTI", EMAIL, product_id="P06")["reason_code"],
          "warranty_expired")
    check("needs product", tools.claim_warranty("W-MULTI", EMAIL)["reason_code"], "product_required")
    check("wrong product", tools.claim_warranty("W-ONE", EMAIL, product_id="P99")["reason_code"],
          "product_not_in_order")
    assert count("warranty_claims") == 0

    check("valid, laptop (24 months)", tools.claim_warranty("W-MULTI", EMAIL, product_id="P07").get("success"), True)
    check("valid, single product", tools.claim_warranty("W-ONE", EMAIL).get("success"), True)
    check("claim twice", tools.claim_warranty("W-ONE", EMAIL)["reason_code"], "already_claimed")
    check("claim twice (laptop)", tools.claim_warranty("W-MULTI", EMAIL, product_id="P07")["reason_code"],
          "already_claimed")
    check("claims", count("warranty_claims"), 2)
    check("warranty status", order_row("W-ONE")["warranty_status"], "claimed")
    print("warranty rules: OK")


def race(fn, n=8):
    """Run the same action from n threads at once, each with its own ticket."""
    def attempt(_):
        return fn(tools.create_ticket("test")["ticket_id"])
    with ThreadPoolExecutor(n) as pool:
        return list(pool.map(attempt, range(n)))


def test_parallel_requests_and_tickets():
    add_order("P-REF", delivered_days_ago=2)
    add_order("P-CAN", "processing")
    add_order("P-WAR", delivered_days_ago=10)

    results = race(lambda t: tools.issue_refund("P-REF", EMAIL, 50.0, ticket_id=t))
    check("parallel refunds", sum(1 for r in results if r.get("success")), 1)
    results = race(lambda t: tools.cancel_order("P-CAN", EMAIL, ticket_id=t))
    check("parallel cancels", sum(1 for r in results if r.get("success")), 1)
    results = race(lambda t: tools.claim_warranty("P-WAR", EMAIL, ticket_id=t))
    check("parallel claims", sum(1 for r in results if r.get("success")), 1)

    got = {t["status"]: t["n"] for t in db.query("SELECT status, COUNT(*) AS n FROM tickets GROUP BY status")}
    check("winning tickets closed/cancelled", (got.get("closed"), got.get("cancelled")), (2, 1))

    # a chat ticket is attached by the system, not the model, and closed by the action
    add_order("P-CHAT", "processing")
    ticket = tools.create_ticket("cancel please")
    result = tools.run_tool("cancel_order", {"order_id": "p-chat", "email": EMAIL.upper(), "ticket_id": "T99999"},
                            ticket["ticket_id"])
    check("chat cancel", result.get("ticket_id"), ticket["ticket_id"])
    closed = tools.get_ticket(ticket["ticket_id"])
    check("chat ticket", (closed["status"], closed["order_id"], closed["customer_id"]),
          ("cancelled", "P-CHAT", "C1"))
    assert "error" in tools.cancel_order("P-WAR", "someone@else.com")          # identity check
    print("parallel requests + ticket logging: OK")


def main():
    db.init_db()
    with db.transaction() as conn:
        conn.execute("INSERT INTO customers (customer_id, name, email) VALUES ('C1', 'Test User', ?)", (EMAIL,))
    test_cancellation()
    test_refunds()
    test_warranty()
    test_parallel_requests_and_tickets()
    print("\nALL CHECKS PASSED")


if __name__ == "__main__":
    main()
