import os
import re

from flask import Flask, redirect, render_template, request, session, url_for

from werkzeug.security import check_password_hash

from database.db import create_user, get_db, get_user_by_email, init_db, seed_db

app = Flask(__name__)

# Dev-only fallback secret key — DO NOT use this value in production.
# Always set SPENDLY_SECRET_KEY in the real environment; this constant exists
# only so the app runs out-of-the-box for local development/grading.
DEV_ONLY_SECRET_KEY = "spendly-dev-only-insecure-secret-key-do-not-use-in-prod"

app.secret_key = os.environ.get("SPENDLY_SECRET_KEY", DEV_ONLY_SECRET_KEY)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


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


@app.route("/profile")
def profile():
    if not session.get("user_id"):
        return redirect(url_for("login"))

    user = {
        "name": "Demo User",
        "email": "demo@spendly.com",
        "initials": "DU",
        "member_since": "March 2025",
    }

    stats = {
        "total_spent": "$8,629.00",
        "transaction_count": 24,
        "top_category": "Food",
    }

    transactions = [
        {"date": "2026-07-22", "description": "Grocery run", "category": "Food", "amount": "$1,245.00"},
        {"date": "2026-07-20", "description": "Cab to airport", "category": "Transport", "amount": "$680.00"},
        {"date": "2026-07-18", "description": "Electricity bill", "category": "Bills", "amount": "$2,100.00"},
        {"date": "2026-07-15", "description": "Pharmacy", "category": "Health", "amount": "$450.75"},
        {"date": "2026-07-12", "description": "Movie night", "category": "Entertainment", "amount": "$560.00"},
        {"date": "2026-07-09", "description": "New shoes", "category": "Shopping", "amount": "$2,399.00"},
        {"date": "2026-07-05", "description": "Miscellaneous", "category": "Other", "amount": "$185.25"},
    ]

    categories = [
        {"name": "Food", "amount": "$2,890.00", "percent": 90, "slug": "food"},
        {"name": "Shopping", "amount": "$2,399.00", "percent": 75, "slug": "shopping"},
        {"name": "Bills", "amount": "$2,100.00", "percent": 60, "slug": "bills"},
        {"name": "Transport", "amount": "$680.00", "percent": 45, "slug": "transport"},
        {"name": "Entertainment", "amount": "$560.00", "percent": 30, "slug": "entertainment"},
    ]

    return render_template(
        "profile.html",
        user=user,
        stats=stats,
        transactions=transactions,
        categories=categories,
    )


@app.route("/expenses/add")
def add_expense():
    return "Add expense — coming in Step 7"


@app.route("/expenses/<int:id>/edit")
def edit_expense(id):
    return "Edit expense — coming in Step 8"


@app.route("/expenses/<int:id>/delete")
def delete_expense(id):
    return "Delete expense — coming in Step 9"


if __name__ == "__main__":
    with app.app_context():
        init_db()
        seed_db()
    app.run(debug=True, port=5001)
