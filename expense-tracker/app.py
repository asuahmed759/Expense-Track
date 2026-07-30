import os
import re
from datetime import datetime

from flask import Flask, abort, redirect, render_template, request, session, url_for

from werkzeug.security import check_password_hash

from database.db import (
    CATEGORIES,
    add_expense as db_add_expense,
    create_user,
    get_db,
    get_user_by_email,
    init_db,
    seed_db,
    delete_expense as db_delete_expense,
    update_expense as db_update_expense,
)
from database.queries import (
    get_category_breakdown,
    get_expense_by_id,
    get_recent_transactions,
    get_summary_stats,
    get_user_by_id,
)

app = Flask(__name__)

# Dev-only fallback secret key — DO NOT use this value in production.
# Always set SPENDLY_SECRET_KEY in the real environment; this constant exists
# only so the app runs out-of-the-box for local development/grading.
DEV_ONLY_SECRET_KEY = "spendly-dev-only-insecure-secret-key-do-not-use-in-prod"

app.secret_key = os.environ.get("SPENDLY_SECRET_KEY", DEV_ONLY_SECRET_KEY)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #

@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")

    if not name:
        return render_template(
            "register.html", error="Please enter your name.", name=name, email=email
        )

    if not EMAIL_RE.match(email):
        return render_template(
            "register.html", error="Please enter a valid email address.", name=name, email=email
        )

    if len(password) < 8:
        return render_template(
            "register.html",
            error="Password must be at least 8 characters long.",
            name=name,
            email=email,
        )

    if get_user_by_email(email) is not None:
        return render_template(
            "register.html", error="An account with that email already exists.", name=name, email=email
        )

    user_id = create_user(name, email, password)
    session["user_id"] = user_id
    return redirect(url_for("landing"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")

    user = get_user_by_email(email)
    if user is None or not check_password_hash(user["password_hash"], password):
        return render_template(
            "login.html", error="Invalid email or password.", email=email
        )

    session["user_id"] = user["id"]
    return redirect(url_for("landing"))


@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


@app.route("/logout")
def logout():
    session.pop("user_id", None)
    return redirect(url_for("landing"))


def format_currency(amount):
    """Render a numeric amount as a USD string, e.g. 1245.5 -> "$1,245.50"."""
    return "${:,.2f}".format(amount or 0)


def _initials(name):
    letters = "".join(part[0] for part in name.split()[:2] if part)
    return letters.upper() or "?"


def _member_since(created_at):
    """Format a users.created_at value ('YYYY-MM-DD HH:MM:SS') as 'Month YYYY'."""
    dt = datetime.strptime(created_at.split(".")[0], "%Y-%m-%d %H:%M:%S")
    return dt.strftime("%B %Y")


def _parse_filter_dates(args):
    """Parse and validate start_date/end_date query params.

    Returns (start_date, end_date, error) where start_date/end_date are the
    validated 'YYYY-MM-DD' strings (or None if absent), and error is a
    user-facing message (or None). On any validation failure, both dates are
    returned as None so callers fall back to unfiltered, all-time data.
    """
    start_raw = (args.get("start_date") or "").strip()
    end_raw = (args.get("end_date") or "").strip()

    if not start_raw and not end_raw:
        return None, None, None

    def _valid(value):
        if not value:
            return True
        if not DATE_RE.match(value):
            return False
        try:
            datetime.strptime(value, "%Y-%m-%d")
        except ValueError:
            return False
        return True

    if not _valid(start_raw) or not _valid(end_raw):
        return None, None, "Invalid date format. Please use YYYY-MM-DD."

    start_date = start_raw or None
    end_date = end_raw or None

    if start_date and end_date and start_date > end_date:
        return None, None, "Start date must be before end date."

    return start_date, end_date, None


def _parse_expense_form(form):
    """Parse and validate the add-expense form.

    Returns (amount, category, date, description, error) where
    amount/category/date are validated values (or None if invalid) and
    description is always the stripped raw value, so callers can repopulate
    the form on failure. error is a user-facing message, or None on success.
    """
    amount_raw = (form.get("amount") or "").strip()
    category = (form.get("category") or "").strip()
    date_raw = (form.get("date") or "").strip()
    description = (form.get("description") or "").strip()

    try:
        amount = float(amount_raw)
    except ValueError:
        return None, None, None, description, "Please enter a valid amount."

    if amount <= 0:
        return None, None, None, description, "Amount must be greater than zero."

    if category not in CATEGORIES:
        return None, None, None, description, "Please choose a valid category."

    if not DATE_RE.match(date_raw):
        return None, None, None, description, "Invalid date format. Please use YYYY-MM-DD."

    try:
        datetime.strptime(date_raw, "%Y-%m-%d")
    except ValueError:
        return None, None, None, description, "Invalid date format. Please use YYYY-MM-DD."

    return amount, category, date_raw, description, None


def _build_transaction_history(user_id, start_date=None, end_date=None):
    """Return the list of dicts for the transaction-history table.

    Owned by subagent 1 (transaction history). Must return a list of dicts, each with:
      date (str), description (str), category (str), amount (str, via format_currency)
    Source: database.queries.get_recent_transactions(user_id).
    """
    rows = get_recent_transactions(user_id, start_date=start_date, end_date=end_date)
    return [
        {
            "id": row["id"],
            "date": row["date"],
            "description": row["description"],
            "category": row["category"],
            "amount": format_currency(row["amount"]),
        }
        for row in rows
    ]


def _build_summary_stats(user_id, start_date=None, end_date=None):
    """Return the dict for the summary-stats row.

    Owned by subagent 2 (summary stats). Must return a dict with:
      total_spent (str, via format_currency), transaction_count (int),
      top_category (str, "—" if the user has no expenses)
    Source: database.queries.get_summary_stats(user_id).
    """
    stats = get_summary_stats(user_id, start_date=start_date, end_date=end_date)
    return {
        "total_spent": format_currency(stats["total_spent"]),
        "transaction_count": stats["transaction_count"],
        "top_category": stats["top_category"] if stats["top_category"] is not None else "—",
    }


def _build_category_breakdown(user_id, start_date=None, end_date=None):
    """Return the list of dicts for the category-breakdown bars.

    Owned by subagent 3 (category breakdown). Must return a list of dicts, each with:
      name (str), amount (str, via format_currency), percent (int, rounded to the
      nearest 5 so it maps onto a bar-w-* CSS class), slug (str, category name
      lowercased — matches the existing cat-badge-*/cat-bar-* CSS classes)
    Source: database.queries.get_category_breakdown(user_id).
    """
    breakdown = get_category_breakdown(user_id, start_date=start_date, end_date=end_date)
    if not breakdown:
        return []

    return [
        {
            "name": item["name"],
            "amount": format_currency(item["amount"]),
            "percent": round(item["pct"] / 5) * 5,
            "slug": item["name"].lower(),
        }
        for item in breakdown
    ]


@app.route("/profile")
def profile():
    if not session.get("user_id"):
        return redirect(url_for("login"))

    user_id = session["user_id"]
    user_row = get_user_by_id(user_id)

    user = {
        "name": user_row["name"],
        "email": user_row["email"],
        "initials": _initials(user_row["name"]),
        "member_since": _member_since(user_row["created_at"]),
    }

    start_date, end_date, filter_error = _parse_filter_dates(request.args)

    stats = _build_summary_stats(user_id, start_date=start_date, end_date=end_date)
    transactions = _build_transaction_history(user_id, start_date=start_date, end_date=end_date)
    categories = _build_category_breakdown(user_id, start_date=start_date, end_date=end_date)

    return render_template(
        "profile.html",
        user=user,
        stats=stats,
        transactions=transactions,
        categories=categories,
        filter_error=filter_error,
        start_date=start_date or "",
        end_date=end_date or "",
    )


@app.route("/analytics")
def analytics():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    return render_template("analytics.html")


@app.route("/expenses/add", methods=["GET", "POST"])
def add_expense():
    if not session.get("user_id"):
        return redirect(url_for("login"))

    if request.method == "GET":
        return render_template(
            "add_expense.html",
            categories=CATEGORIES,
            date=datetime.now().strftime("%Y-%m-%d"),
        )

    amount, category, date, description, error = _parse_expense_form(request.form)

    if error:
        return render_template(
            "add_expense.html",
            categories=CATEGORIES,
            error=error,
            amount=request.form.get("amount", ""),
            category=request.form.get("category", ""),
            date=request.form.get("date", ""),
            description=description,
        )

    db_add_expense(session["user_id"], amount, category, date, description or None)
    return redirect(url_for("profile"))


@app.route("/expenses/<int:id>/edit", methods=["GET", "POST"])
def edit_expense(id):
    if not session.get("user_id"):
        return redirect(url_for("login"))

    expense = get_expense_by_id(id)
    if expense is None or expense["user_id"] != session["user_id"]:
        abort(404)

    if request.method == "GET":
        return render_template(
            "edit_expense.html",
            categories=CATEGORIES,
            expense=expense,
            amount=expense["amount"],
            category=expense["category"],
            date=expense["date"],
            description=expense["description"],
        )

    amount, category, date, description, error = _parse_expense_form(request.form)

    if error:
        return render_template(
            "edit_expense.html",
            categories=CATEGORIES,
            expense=expense,
            error=error,
            amount=request.form.get("amount", ""),
            category=request.form.get("category", ""),
            date=request.form.get("date", ""),
            description=description,
        )

    db_update_expense(id, session["user_id"], amount, category, date, description or None)
    return redirect(url_for("profile"))


@app.route("/expenses/<int:id>/delete", methods=["POST"])
def delete_expense(id):
    if not session.get("user_id"):
        return redirect(url_for("login"))

    expense = get_expense_by_id(id)
    if expense is None or expense["user_id"] != session["user_id"]:
        abort(404)

    db_delete_expense(id, session["user_id"])
    return redirect(url_for("profile"))


if __name__ == "__main__":
    with app.app_context():
        init_db()
        seed_db()
    app.run(debug=True, port=5001)
