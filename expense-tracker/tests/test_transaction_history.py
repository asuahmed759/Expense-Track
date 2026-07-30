from database.db import get_db, get_user_by_email
from database.queries import get_recent_transactions

from app import _build_transaction_history


def test_get_recent_transactions_orders_newest_first(app):
    with app.app_context():
        demo_user = get_user_by_email("demo@spendly.com")
        rows = get_recent_transactions(demo_user["id"])

    assert len(rows) == 8
    # Newest date first.
    assert rows[0]["description"] == "Restaurant dinner"
    assert rows[0]["category"] == "Food"
    assert rows[-1]["description"] == "Groceries"

    dates = [row["date"] for row in rows]
    assert dates == sorted(dates, reverse=True)


def test_get_recent_transactions_respects_limit(app):
    with app.app_context():
        demo_user = get_user_by_email("demo@spendly.com")
        rows = get_recent_transactions(demo_user["id"], limit=3)

    assert len(rows) == 3


def test_get_recent_transactions_tiebreaks_on_created_at(app):
    with app.app_context():
        demo_user = get_user_by_email("demo@spendly.com")
        conn = get_db()
        # Two expenses on the same date with explicit, distinct created_at
        # timestamps (the column defaults to second-resolution "now", which
        # isn't reliable to differentiate within a fast test) — the later
        # created_at should come first.
        conn.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (demo_user["id"], 10.00, "Other", "2099-01-01", "Older insert", "2099-01-01 10:00:00"),
        )
        conn.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (demo_user["id"], 20.00, "Other", "2099-01-01", "Newer insert", "2099-01-01 11:00:00"),
        )
        conn.commit()
        conn.close()

        rows = get_recent_transactions(demo_user["id"], limit=2)

    assert rows[0]["description"] == "Newer insert"
    assert rows[1]["description"] == "Older insert"


def test_get_recent_transactions_empty_for_user_with_no_expenses(app, login):
    with app.app_context():
        user_id = login()
        rows = get_recent_transactions(user_id)

    assert rows == []


def test_build_transaction_history_empty_list_for_no_expenses(app, login):
    with app.app_context():
        user_id = login()
        transactions = _build_transaction_history(user_id)

    assert transactions == []


def test_build_transaction_history_formats_for_template(app):
    with app.app_context():
        demo_user = get_user_by_email("demo@spendly.com")
        transactions = _build_transaction_history(demo_user["id"])

    assert len(transactions) == 8
    first = transactions[0]
    assert set(first.keys()) == {"id", "date", "description", "category", "amount"}
    assert first["description"] == "Restaurant dinner"
    assert first["category"] == "Food"
    assert first["amount"] == "$32.40"

    # All amounts are formatted with a leading dollar sign.
    assert all(tx["amount"].startswith("$") for tx in transactions)
