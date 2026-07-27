import database.db as db_module
from database.queries import get_category_breakdown


def test_get_category_breakdown_demo_user(app, client):
    demo_user = db_module.get_user_by_email("demo@spendly.com")
    breakdown = get_category_breakdown(demo_user["id"])

    assert len(breakdown) == 7

    amounts = [item["amount"] for item in breakdown]
    assert amounts == sorted(amounts, reverse=True)

    names = {item["name"] for item in breakdown}
    assert names == set(db_module.CATEGORIES)

    for item in breakdown:
        assert isinstance(item["pct"], int)

    assert sum(item["pct"] for item in breakdown) == 100


def test_get_category_breakdown_no_expenses(app, client, login):
    user_id = login()
    breakdown = get_category_breakdown(user_id)
    assert breakdown == []


def test_build_category_breakdown(app, client):
    from app import _build_category_breakdown

    demo_user = db_module.get_user_by_email("demo@spendly.com")
    categories = _build_category_breakdown(demo_user["id"])

    assert len(categories) == 7

    for cat in categories:
        assert cat["amount"].startswith("$")
        assert cat["percent"] % 5 == 0
        assert cat["slug"] == cat["name"].lower()


def test_build_category_breakdown_no_expenses(app, client, login):
    from app import _build_category_breakdown

    user_id = login()
    categories = _build_category_breakdown(user_id)
    assert categories == []
