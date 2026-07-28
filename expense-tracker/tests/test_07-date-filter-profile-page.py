"""Tests for Step 7 — Date Filter for Profile Page.

Spec: .claude/specs/07-date-filter-profile-page.md

These tests exercise `GET /profile` purely through the Flask test client and
assert on the rendered HTML / status codes / redirects the spec promises.
They do not assume anything about how `app.py` or `database/queries.py`
implement the filter internally — expected totals/counts/top-categories are
computed independently in this file from the seeded demo user's raw expense
rows (fetched directly from the DB), not from the app's own aggregation
helpers.

Fixtures `app`, `client`, and `login` come from `tests/conftest.py`.
"""

import re
from datetime import datetime, timedelta

import pytest

from database.db import get_db, get_user_by_email


# --------------------------------------------------------------------- #
# Local fixtures                                                         #
# --------------------------------------------------------------------- #

@pytest.fixture
def demo_client(client):
    """A test client logged in as the seeded demo user (demo@spendly.com)."""
    response = client.post(
        "/login",
        data={"email": "demo@spendly.com", "password": "demo123"},
        follow_redirects=True,
    )
    assert response.status_code == 200, "Demo user login must succeed for these tests to run"
    return client


@pytest.fixture
def demo_expenses(app):
    """The seeded demo user's expenses as plain dicts, ordered oldest-first by date.

    Fetched directly via a parameterised SQL query so expected values in the
    tests below are independent of any app-level aggregation code.
    """
    with app.app_context():
        demo_user = get_user_by_email("demo@spendly.com")
        conn = get_db()
        rows = conn.execute(
            "SELECT amount, category, date, description FROM expenses "
            "WHERE user_id = ? ORDER BY date ASC, created_at ASC",
            (demo_user["id"],),
        ).fetchall()
        conn.close()
    expenses = [dict(row) for row in rows]
    assert len(expenses) == 8, "Seed data is expected to contain 8 demo expenses"
    return expenses


# --------------------------------------------------------------------- #
# Helpers                                                                #
# --------------------------------------------------------------------- #

def _money(amount):
    """Format a number the way the app is documented to format currency."""
    return "${:,.2f}".format(amount)


def _expected_stats(expenses):
    """Independently compute (total, count, top_category) from raw rows."""
    total = sum(e["amount"] for e in expenses)
    count = len(expenses)
    totals_by_category = {}
    for e in expenses:
        totals_by_category[e["category"]] = totals_by_category.get(e["category"], 0) + e["amount"]
    top_category = max(totals_by_category, key=totals_by_category.get) if totals_by_category else None
    return total, count, top_category


def _stat_value_present(html_bytes, value):
    """Whether `value` is rendered inside a summary-stat value element."""
    return f'<span class="mock-stat-value">{value}</span>'.encode() in html_bytes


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


# --------------------------------------------------------------------- #
# Regression: no query string still shows all-time data                 #
# --------------------------------------------------------------------- #

def test_profile_no_query_string_shows_all_time_data(demo_client, demo_expenses):
    response = demo_client.get("/profile")
    assert response.status_code == 200
    html = response.data

    total, count, top_category = _expected_stats(demo_expenses)
    assert _stat_value_present(html, _money(total)), "Expected the all-time total spent"
    assert _stat_value_present(html, count), "Expected the all-time transaction count"
    assert _stat_value_present(html, top_category), "Expected the all-time top category"

    for expense in demo_expenses:
        assert expense["description"].encode() in html, (
            f"{expense['description']!r} should be visible with no filter applied"
        )


# --------------------------------------------------------------------- #
# Valid range covering a subset of the seeded expenses                  #
# --------------------------------------------------------------------- #

def test_profile_valid_range_scopes_subset_of_expenses(demo_client, demo_expenses):
    subset = demo_expenses[-4:]
    excluded = demo_expenses[:-4]
    start_date = subset[0]["date"]
    end_date = subset[-1]["date"]

    response = demo_client.get(f"/profile?start_date={start_date}&end_date={end_date}")
    assert response.status_code == 200
    html = response.data

    total, count, top_category = _expected_stats(subset)
    assert _stat_value_present(html, _money(total)), "Total spent must reflect only the filtered subset"
    assert _stat_value_present(html, count), "Transaction count must reflect only the filtered subset"
    assert _stat_value_present(html, top_category), "Top category must reflect only the filtered subset"

    for expense in subset:
        assert expense["description"].encode() in html, (
            f"{expense['description']!r} is inside the filter range and should appear"
        )

    for expense in excluded:
        assert expense["description"].encode() not in html, (
            f"{expense['description']!r} is outside the filter range and must not appear"
        )

    subset_categories = {e["category"] for e in subset}
    excluded_only_categories = {e["category"] for e in excluded} - subset_categories
    for category in excluded_only_categories:
        assert category.encode() not in html, (
            f"Category {category!r} has no spend in range and must not appear in the breakdown"
        )


# --------------------------------------------------------------------- #
# Valid range matching zero expenses                                    #
# --------------------------------------------------------------------- #

def test_profile_valid_range_with_zero_matches_returns_empty_state(demo_client, demo_expenses):
    latest_date = max(e["date"] for e in demo_expenses)
    latest = datetime.strptime(latest_date, "%Y-%m-%d")
    future_start = (latest + timedelta(days=100)).strftime("%Y-%m-%d")
    future_end = (latest + timedelta(days=110)).strftime("%Y-%m-%d")

    response = demo_client.get(f"/profile?start_date={future_start}&end_date={future_end}")
    assert response.status_code == 200
    html = response.data

    assert _stat_value_present(html, _money(0)), "Expected $0.00 total spent for a non-matching range"
    assert _stat_value_present(html, 0), "Expected 0 transactions for a non-matching range"
    assert b"No transactions yet" in html, "Expected the existing empty transactions state to be reused"
    assert b"No expenses recorded yet." in html, "Expected the existing empty category-breakdown state to be reused"

    for expense in demo_expenses:
        assert expense["description"].encode() not in html, (
            f"{expense['description']!r} is outside the filter range and must not appear"
        )


# --------------------------------------------------------------------- #
# Open-ended ranges: only start_date, only end_date                     #
# --------------------------------------------------------------------- #

def test_profile_only_start_date_is_open_ended(demo_client, demo_expenses):
    midpoint = len(demo_expenses) // 2
    start_date = demo_expenses[midpoint]["date"]
    subset = [e for e in demo_expenses if e["date"] >= start_date]
    excluded = [e for e in demo_expenses if e["date"] < start_date]
    assert subset and excluded, "Test setup requires both included and excluded expenses"

    response = demo_client.get(f"/profile?start_date={start_date}")
    assert response.status_code == 200
    html = response.data

    total, count, top_category = _expected_stats(subset)
    assert _stat_value_present(html, _money(total))
    assert _stat_value_present(html, count)
    assert _stat_value_present(html, top_category)

    for expense in subset:
        assert expense["description"].encode() in html
    for expense in excluded:
        assert expense["description"].encode() not in html


def test_profile_only_end_date_is_open_ended(demo_client, demo_expenses):
    midpoint = len(demo_expenses) // 2
    end_date = demo_expenses[midpoint]["date"]
    subset = [e for e in demo_expenses if e["date"] <= end_date]
    excluded = [e for e in demo_expenses if e["date"] > end_date]
    assert subset and excluded, "Test setup requires both included and excluded expenses"

    response = demo_client.get(f"/profile?end_date={end_date}")
    assert response.status_code == 200
    html = response.data

    total, count, top_category = _expected_stats(subset)
    assert _stat_value_present(html, _money(total))
    assert _stat_value_present(html, count)
    assert _stat_value_present(html, top_category)

    for expense in subset:
        assert expense["description"].encode() in html
    for expense in excluded:
        assert expense["description"].encode() not in html


# --------------------------------------------------------------------- #
# Filter form echoes submitted values                                   #
# --------------------------------------------------------------------- #

def test_profile_filter_inputs_echo_submitted_values(demo_client, demo_expenses):
    start_date = demo_expenses[0]["date"]
    end_date = demo_expenses[-1]["date"]

    response = demo_client.get(f"/profile?start_date={start_date}&end_date={end_date}")
    assert response.status_code == 200
    html = response.data.decode()

    assert _input_value(html, "start_date") == start_date, "start_date input must echo the submitted value"
    assert _input_value(html, "end_date") == end_date, "end_date input must echo the submitted value"


def test_profile_no_filter_leaves_inputs_blank(demo_client):
    response = demo_client.get("/profile")
    assert response.status_code == 200
    html = response.data.decode()

    assert _input_value(html, "start_date") == "", "start_date input should be blank with no filter applied"
    assert _input_value(html, "end_date") == "", "end_date input should be blank with no filter applied"


# --------------------------------------------------------------------- #
# Validation: start_date after end_date                                 #
# --------------------------------------------------------------------- #

def test_profile_start_after_end_date_falls_back_without_crashing(demo_client, demo_expenses):
    reversed_start = demo_expenses[-1]["date"]
    reversed_end = demo_expenses[0]["date"]
    assert reversed_start > reversed_end, "Test setup requires start > end"

    response = demo_client.get(f"/profile?start_date={reversed_start}&end_date={reversed_end}")
    assert response.status_code == 200, "An invalid range must not raise a server error"
    html = response.data

    total, count, top_category = _expected_stats(demo_expenses)
    assert _stat_value_present(html, _money(total)), "Expected fallback to the all-time total"
    assert _stat_value_present(html, count), "Expected fallback to the all-time count"
    assert _stat_value_present(html, top_category), "Expected fallback to the all-time top category"

    error = _error_message(html)
    assert error, "Expected an error message to be surfaced when start_date is after end_date"


# --------------------------------------------------------------------- #
# Validation: malformed date strings                                    #
# --------------------------------------------------------------------- #

@pytest.mark.parametrize(
    "bad_start_date",
    [
        "not-a-date",
        "07/28/2026",
        "2026-13-01",
        "2026-02-30",
    ],
    ids=["non-date-text", "wrong-format", "invalid-month", "invalid-day"],
)
def test_profile_malformed_start_date_falls_back_without_crashing(demo_client, demo_expenses, bad_start_date):
    response = demo_client.get(f"/profile?start_date={bad_start_date}")
    assert response.status_code == 200, "A malformed date must not raise a server error"
    html = response.data

    total, count, top_category = _expected_stats(demo_expenses)
    assert _stat_value_present(html, _money(total)), "Expected fallback to the all-time total"
    assert _stat_value_present(html, count), "Expected fallback to the all-time count"

    error = _error_message(html)
    assert error, "Expected an error message to be surfaced for a malformed date"


def test_profile_malformed_end_date_falls_back_without_crashing(demo_client, demo_expenses):
    response = demo_client.get("/profile?end_date=13/40/2026")
    assert response.status_code == 200, "A malformed date must not raise a server error"
    html = response.data

    total, count, top_category = _expected_stats(demo_expenses)
    assert _stat_value_present(html, _money(total)), "Expected fallback to the all-time total"
    assert _stat_value_present(html, count), "Expected fallback to the all-time count"

    error = _error_message(html)
    assert error, "Expected an error message to be surfaced for a malformed date"


# --------------------------------------------------------------------- #
# Auth guard: unchanged with filter params present                      #
# --------------------------------------------------------------------- #

@pytest.mark.parametrize(
    "query_string",
    ["", "?start_date=2026-01-01&end_date=2026-01-31", "?start_date=2026-01-01", "?end_date=2026-01-31"],
    ids=["no-params", "full-range", "start-only", "end-only"],
)
def test_profile_unauthenticated_redirects_to_login(client, query_string):
    response = client.get(f"/profile{query_string}")
    assert response.status_code == 302, "Unauthenticated /profile must redirect, not render"
    assert "/login" in response.headers["Location"], "Unauthenticated /profile must redirect to /login"


# --------------------------------------------------------------------- #
# User scoping: filtering must not leak another user's expenses         #
# --------------------------------------------------------------------- #

def test_profile_filter_does_not_leak_other_users_expenses(app, client, login):
    login(name="User A", email="usera@example.com", password="password123")
    client.get("/logout")

    user_b_id = login(name="User B", email="userb@example.com", password="password123")
    with app.app_context():
        conn = get_db()
        conn.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_b_id, 999.99, "Shopping", "2026-06-15", "User B secret purchase"),
        )
        conn.commit()
        conn.close()
    client.get("/logout")

    login_response = client.post(
        "/login",
        data={"email": "usera@example.com", "password": "password123"},
        follow_redirects=True,
    )
    assert login_response.status_code == 200

    response = client.get("/profile?start_date=2026-06-01&end_date=2026-06-30")
    assert response.status_code == 200
    html = response.data

    assert b"User B secret purchase" not in html, "User A must never see User B's expenses"
    assert _stat_value_present(html, _money(0)), "User A has no expenses in range, total must be $0.00"
    assert _stat_value_present(html, 0), "User A has no expenses in range, count must be 0"
    assert b"No transactions yet" in html
