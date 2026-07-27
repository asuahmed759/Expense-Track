from database.db import get_user_by_email
from database.queries import get_summary_stats

from app import _build_summary_stats


def test_get_summary_stats_for_user_with_expenses(app):
    with app.app_context():
        demo_user = get_user_by_email("demo@spendly.com")
        stats = get_summary_stats(demo_user["id"])

    assert stats["total_spent"] == 418.89
    assert stats["transaction_count"] == 8
    assert stats["top_category"] == "Bills"


def test_get_summary_stats_for_user_with_no_expenses(app, login):
    with app.app_context():
        user_id = login()
        stats = get_summary_stats(user_id)

    assert stats["total_spent"] == 0
    assert stats["transaction_count"] == 0
    assert stats["top_category"] is None


def test_build_summary_stats_formats_for_template(app, login):
    with app.app_context():
        user_id = login()
        stats = _build_summary_stats(user_id)

    assert stats["total_spent"] == "$0.00"
    assert stats["transaction_count"] == 0
    assert stats["top_category"] == "—"
