"""Tests for Step 8 — Add Expense.

Spec: .claude/specs/08-add-expense.md

These tests exercise `GET/POST /expenses/add` purely through the Flask test
client and assert on the behavior the spec promises: auth guarding, form
rendering, server-side validation of amount/category/date, DB side effects,
and that new expenses are always scoped to the logged-in user. Nothing here
assumes internals of `app.py` or `database/db.py` beyond the public route
contract, the `CATEGORIES` list, and the `expenses` table columns already
described in `CLAUDE.md`.

Fixtures `app`, `client`, and `login` come from `tests/conftest.py`.
"""

import re
from datetime import datetime

import pytest

from database.db import CATEGORIES, get_db


# --------------------------------------------------------------------- #
# Helpers                                                                #
# --------------------------------------------------------------------- #

def _input_value(html, field_name):
    """Extract the value="" attribute of <input name="field_name" ...>, or None."""
    tag_match = re.search(rf'<input[^>]*name="{field_name}"[^>]*>', html)
    if not tag_match:
        return None
    value_match = re.search(r'value="([^"]*)"', tag_match.group(0))
    return value_match.group(1) if value_match else None


def _error_message(html_bytes):
    """Return the stripped contents of the app-wide `.auth-error` box, or None."""
    match = re.search(rb'<div class="auth-error">(.*?)</div>', html_bytes, re.DOTALL)
    return match.group(1).strip() if match else None


def _expenses_for_user(app, user_id):
    """Fetch all expense rows for a user directly via a parameterised query."""
    with app.app_context():
        conn = get_db()
        rows = conn.execute(
            "SELECT id, user_id, amount, category, date, description FROM expenses "
            "WHERE user_id = ?",
            (user_id,),
        ).fetchall()
        conn.close()
    return [dict(row) for row in rows]


def _all_expenses(app):
    """Fetch every expense row in the DB (used to assert nothing was inserted)."""
    with app.app_context():
        conn = get_db()
        rows = conn.execute("SELECT id, user_id, amount, category, date FROM expenses").fetchall()
        conn.close()
    return [dict(row) for row in rows]


VALID_FORM = {
    "amount": "42.50",
    "category": "Food",
    "date": "2026-07-15",
    "description": "Coffee run",
}


# --------------------------------------------------------------------- #
# Auth guard                                                             #
# --------------------------------------------------------------------- #

def test_get_add_expense_unauthenticated_redirects_to_login(client):
    response = client.get("/expenses/add")
    assert response.status_code == 302, "Unauthenticated GET /expenses/add must redirect, not render"
    assert "/login" in response.headers["Location"]


def test_post_add_expense_unauthenticated_redirects_to_login(client, app):
    response = client.post("/expenses/add", data=VALID_FORM)
    assert response.status_code == 302, "Unauthenticated POST /expenses/add must redirect, not process the form"
    assert "/login" in response.headers["Location"]
    assert _all_expenses(app) == [], "No expense should be inserted for an unauthenticated request"


# --------------------------------------------------------------------- #
# GET renders the form                                                  #
# --------------------------------------------------------------------- #

def test_get_add_expense_authenticated_renders_form(app, client, login):
    login()
    response = client.get("/expenses/add")
    assert response.status_code == 200
    html = response.data.decode()

    assert '<form' in html, "Expected the add-expense form to be rendered"
    assert 'name="amount"' in html
    assert 'name="category"' in html
    assert 'name="date"' in html
    assert 'name="description"' in html
    for category in CATEGORIES:
        assert category in html, f"Expected category {category!r} to be offered as an option"


def test_get_add_expense_date_defaults_to_today(app, client, login):
    login()
    response = client.get("/expenses/add")
    assert response.status_code == 200
    html = response.data.decode()

    today = datetime.now().strftime("%Y-%m-%d")
    assert _input_value(html, "date") == today, "The date input should default to today's date"


# --------------------------------------------------------------------- #
# Happy path: valid submission creates a row and shows up on /profile   #
# --------------------------------------------------------------------- #

def test_post_valid_expense_creates_row_and_redirects_to_profile(app, client, login):
    user_id = login()

    response = client.post("/expenses/add", data=VALID_FORM)

    assert response.status_code == 302, "A valid submission should redirect (not re-render the form)"
    assert response.headers["Location"].endswith("/profile"), "Should redirect to /profile on success"

    rows = _expenses_for_user(app, user_id)
    assert len(rows) == 1, "Expected exactly one new expense row for this user"
    row = rows[0]
    assert row["amount"] == pytest.approx(42.50)
    assert row["category"] == "Food"
    assert row["date"] == "2026-07-15"
    assert row["description"] == "Coffee run"


def test_new_expense_appears_on_profile_stats_transactions_and_breakdown(app, client, login):
    login()

    response = client.post("/expenses/add", data=VALID_FORM, follow_redirects=True)
    assert response.status_code == 200
    html = response.data

    assert b"Coffee run" in html, "New expense description should appear in Recent Transactions"
    assert b"Food" in html, "New expense category should appear in the category breakdown"
    assert b"$42.50" in html, "New expense amount should be reflected in the summary stats"


# --------------------------------------------------------------------- #
# Validation: amount                                                    #
# --------------------------------------------------------------------- #

@pytest.mark.parametrize(
    "bad_amount",
    ["abc", "0", "-5", "-0.01", ""],
    ids=["non-numeric", "zero", "negative", "negative-decimal", "missing"],
)
def test_post_invalid_amount_rejected_no_row_inserted(app, client, login, bad_amount):
    user_id = login()
    form = dict(VALID_FORM, amount=bad_amount)

    response = client.post("/expenses/add", data=form)

    assert response.status_code == 200, "Invalid amount should re-render the form, not redirect"
    assert _expenses_for_user(app, user_id) == [], "No row should be inserted for an invalid amount"
    error = _error_message(response.data)
    assert error, "Expected an error message to be shown for an invalid amount"


# --------------------------------------------------------------------- #
# Validation: category                                                  #
# --------------------------------------------------------------------- #

def test_post_category_outside_categories_rejected_no_row_inserted(app, client, login):
    user_id = login()
    form = dict(VALID_FORM, category="Groceries")  # crafted value, not in CATEGORIES
    assert "Groceries" not in CATEGORIES, "Test setup requires a category outside the fixed list"

    response = client.post("/expenses/add", data=form)

    assert response.status_code == 200, "Invalid category should re-render the form, not redirect"
    assert _expenses_for_user(app, user_id) == [], "No row should be inserted for a category outside CATEGORIES"
    error = _error_message(response.data)
    assert error, "Expected an error message to be shown for an invalid category"


def test_post_missing_category_rejected_no_row_inserted(app, client, login):
    user_id = login()
    form = dict(VALID_FORM)
    form.pop("category")

    response = client.post("/expenses/add", data=form)

    assert response.status_code == 200
    assert _expenses_for_user(app, user_id) == [], "No row should be inserted when category is missing"
    error = _error_message(response.data)
    assert error, "Expected an error message to be shown when category is missing"


# --------------------------------------------------------------------- #
# Validation: date                                                      #
# --------------------------------------------------------------------- #

@pytest.mark.parametrize(
    "bad_date",
    ["not-a-date", "07/28/2026", "2026-13-01", "2026-02-30", ""],
    ids=["non-date-text", "wrong-format", "invalid-month", "invalid-day", "missing"],
)
def test_post_invalid_date_rejected_no_row_inserted(app, client, login, bad_date):
    user_id = login()
    form = dict(VALID_FORM, date=bad_date)

    response = client.post("/expenses/add", data=form)

    assert response.status_code == 200, "Invalid date should re-render the form, not redirect"
    assert _expenses_for_user(app, user_id) == [], "No row should be inserted for an invalid date"
    error = _error_message(response.data)
    assert error, "Expected an error message to be shown for an invalid date"


# --------------------------------------------------------------------- #
# Validation: description is optional                                   #
# --------------------------------------------------------------------- #

def test_post_without_description_still_succeeds(app, client, login):
    user_id = login()
    form = dict(VALID_FORM)
    form.pop("description")

    response = client.post("/expenses/add", data=form)

    assert response.status_code == 302, "Omitting description must not block a valid submission"
    assert response.headers["Location"].endswith("/profile")

    rows = _expenses_for_user(app, user_id)
    assert len(rows) == 1
    assert not rows[0]["description"], "description should be stored as NULL/empty when omitted"


def test_post_with_blank_description_still_succeeds(app, client, login):
    user_id = login()
    form = dict(VALID_FORM, description="   ")

    response = client.post("/expenses/add", data=form)

    assert response.status_code == 302
    rows = _expenses_for_user(app, user_id)
    assert len(rows) == 1
    assert not rows[0]["description"], "A whitespace-only description should be stripped to empty/NULL"


# --------------------------------------------------------------------- #
# Form re-population on validation failure                              #
# --------------------------------------------------------------------- #

def test_invalid_submission_preserves_submitted_values(app, client, login):
    login()
    form = dict(VALID_FORM, amount="not-a-number", description="Keep me")

    response = client.post("/expenses/add", data=form)
    assert response.status_code == 200
    html = response.data.decode()

    assert _input_value(html, "date") == "2026-07-15", "date should be preserved after a failed submission"
    assert "Keep me" in html, "description should be preserved after a failed submission"


# --------------------------------------------------------------------- #
# User scoping: user_id always comes from the session, never the form   #
# --------------------------------------------------------------------- #

def test_expense_always_scoped_to_session_user_ignores_injected_user_id(app, client, login):
    real_user_id = login()
    injected_user_id = real_user_id + 999  # arbitrary id that must never be trusted

    form = dict(VALID_FORM, user_id=str(injected_user_id))
    response = client.post("/expenses/add", data=form)

    assert response.status_code == 302, "A valid submission with an extra user_id field should still succeed"

    real_user_rows = _expenses_for_user(app, real_user_id)
    injected_rows = _expenses_for_user(app, injected_user_id)

    assert len(real_user_rows) == 1, "The expense must be attributed to the logged-in session user"
    assert injected_rows == [], "The expense must never be attributed to a client-submitted user_id"


def test_expense_does_not_leak_to_other_users_expenses_list(app, client, login):
    login(name="User A", email="usera@example.com", password="password123")
    client.get("/logout")

    user_b_id = login(name="User B", email="userb@example.com", password="password123")
    client.post("/expenses/add", data=VALID_FORM)
    client.get("/logout")

    client.post(
        "/login",
        data={"email": "usera@example.com", "password": "password123"},
        follow_redirects=True,
    )
    response = client.get("/profile")
    assert response.status_code == 200
    assert b"Coffee run" not in response.data, "User A must never see User B's newly added expense"

    b_rows = _expenses_for_user(app, user_b_id)
    assert len(b_rows) == 1, "User B's expense should exist and belong only to User B"
