from database.db import get_db


def get_user_by_id(user_id):
    """Return the users row for user_id (sqlite3.Row) or None if it doesn't exist."""
    conn = get_db()
    user = conn.execute(
        "SELECT * FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    conn.close()
    return user


def get_expense_by_id(expense_id):
    """Return the expenses row for expense_id (sqlite3.Row) or None if it doesn't exist.

    Callers are responsible for checking row["user_id"] against the current
    session before using it — ownership is an app-layer check, not baked
    into this read helper (same pattern as get_user_by_id).
    """
    conn = get_db()
    expense = conn.execute(
        "SELECT * FROM expenses WHERE id = ?",
        (expense_id,),
    ).fetchone()
    conn.close()
    return expense


def _date_filter_clause(start_date, end_date):
    """Return (sql_fragment, params) for an optional inclusive date filter.

    sql_fragment is '' when neither bound is given. Only ever contains the
    fixed literal clause text below — bound values always flow through the
    returned params tuple, never string-interpolated into SQL.
    """
    if start_date and end_date:
        return " AND date BETWEEN ? AND ?", (start_date, end_date)
    if start_date:
        return " AND date >= ?", (start_date,)
    if end_date:
        return " AND date <= ?", (end_date,)
    return "", ()


def get_recent_transactions(user_id, limit=10, start_date=None, end_date=None):
    """Return this user's most recent expenses as a list of sqlite3.Row.

    Ordered newest-first (date DESC, created_at DESC as tiebreak).
    Owned by subagent 1 — implement the query below.
    """
    clause, params = _date_filter_clause(start_date, end_date)
    conn = get_db()
    rows = conn.execute(
        f"""
        SELECT * FROM expenses
        WHERE user_id = ?{clause}
        ORDER BY date DESC, created_at DESC
        LIMIT ?
        """,
        (user_id, *params, limit),
    ).fetchall()
    conn.close()
    return rows


def get_summary_stats(user_id, start_date=None, end_date=None):
    """Return {"total_spent": float, "transaction_count": int, "top_category": str or None}
    for this user, scoped by user_id. Zeros/None if the user has no expenses.

    Owned by subagent 2 — implement the query below.
    """
    clause, params = _date_filter_clause(start_date, end_date)
    conn = get_db()

    totals_row = conn.execute(
        f"SELECT SUM(amount) AS total, COUNT(*) AS count FROM expenses WHERE user_id = ?{clause}",
        (user_id, *params),
    ).fetchone()

    top_row = conn.execute(
        f"""
        SELECT category, SUM(amount) AS total
        FROM expenses
        WHERE user_id = ?{clause}
        GROUP BY category
        ORDER BY total DESC
        LIMIT 1
        """,
        (user_id, *params),
    ).fetchone()

    conn.close()

    total_spent = totals_row["total"] if totals_row["total"] is not None else 0.0
    transaction_count = totals_row["count"] or 0
    top_category = top_row["category"] if top_row is not None else None

    return {
        "total_spent": total_spent,
        "transaction_count": transaction_count,
        "top_category": top_category,
    }


def get_category_breakdown(user_id, start_date=None, end_date=None):
    """Return a list of dicts {"name": str, "amount": float, "pct": int} for this user,
    one per category they've spent in, ordered by amount descending. `pct` values must
    be integers that sum to 100 (use rounding, with the largest category absorbing any
    remainder). Empty list if the user has no expenses.

    Owned by subagent 3 — implement the query below.
    """
    clause, params = _date_filter_clause(start_date, end_date)
    conn = get_db()
    rows = conn.execute(
        f"""
        SELECT category, SUM(amount) AS total
        FROM expenses
        WHERE user_id = ?{clause}
        GROUP BY category
        ORDER BY total DESC
        """,
        (user_id, *params),
    ).fetchall()
    conn.close()

    if not rows:
        return []

    grand_total = sum(row["total"] for row in rows)

    breakdown = []
    for row in rows:
        amount = row["total"]
        pct = round((amount / grand_total) * 100) if grand_total else 0
        breakdown.append({"name": row["category"], "amount": amount, "pct": pct})

    remainder = 100 - sum(item["pct"] for item in breakdown)
    if remainder != 0 and breakdown:
        largest = max(breakdown, key=lambda item: item["amount"])
        largest["pct"] += remainder

    return breakdown
