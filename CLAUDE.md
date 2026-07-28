# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

"Spendly" — an expense tracker built with Flask, structured as a step-by-step student project. Steps
1–7 are implemented (database setup, registration, login/logout, profile page with live DB-backed
stats/transactions/category breakdown, and a date-range filter on the profile page). The remaining
expense-management routes (`/expenses/add`, `/expenses/<int:id>/edit`, `/expenses/<int:id>/delete`)
are still placeholder stubs in `app.py`, each returning a bare string naming the step it belongs to
(Steps 8+). When asked to "continue" or "implement the next step," check these placeholders first —
they describe the expected shape of the solution before you design your own. Feature work is spec'd
first via `/create-spec` into `.claude/specs/<step>-<slug>.md`, then implemented on a
`feature/<slug>` branch.

## Commands

All commands run from `expense-tracker/`, with the virtualenv (`expensevenv/`, repo root) activated.

```
# activate venv (Windows)
../expensevenv/Scripts/activate

# install deps
pip install -r requirements.txt

# run the app (http://localhost:5001)
python app.py

# run tests
pytest
```

There is no lint/format tooling configured in this repo.

## Architecture

- `app.py` — single-file Flask app; all routes are registered directly on the module-level `app`
  object (no blueprints).
  - Implemented routes render Jinja templates from `templates/`: `landing`, `register`, `login`,
    `logout`, `profile` (accepts optional `start_date`/`end_date` query params to scope stats,
    transactions, and category breakdown to a date range), `terms`, `privacy`.
  - Placeholder routes (`/expenses/add`, `/expenses/<int:id>/edit`, `/expenses/<int:id>/delete`)
    return bare strings naming the step they belong to (Steps 8+).
  - Private `_build_*`/`_parse_*` helpers in `app.py` shape DB rows into template-ready
    dicts/strings and validate query params — keep new view logic consistent with that pattern
    rather than putting raw query results directly into `render_template()`.
- `database/db.py` — connection, schema, and auth-related helpers:
  - `get_db()` — SQLite connection with `row_factory` and foreign keys enabled.
  - `init_db()` — creates tables with `CREATE TABLE IF NOT EXISTS`.
  - `seed_db()` — inserts sample dev data (no-ops if `users` is already populated).
  - `get_user_by_email()`, `create_user()` — used by registration/login.
- `database/queries.py` — read-side query helpers for the profile page (`get_user_by_id`,
  `get_summary_stats`, `get_recent_transactions`, `get_category_breakdown`), each accepting
  optional `start_date`/`end_date` kwargs for date-range filtering. All query functions call
  `get_db()` internally and close the connection before returning.
- `templates/base.html` — shared layout (nav + footer) all other templates extend via Jinja blocks
  (`title`, `head`, `content`, `scripts`). Nav/footer links use `url_for()` against the route
  functions in `app.py`, so renaming a route function requires updating any `url_for()` calls, not
  just the URL string.
- `static/css/style.css`, `static/js/main.js` — global styles/scripts shared across all pages via
  `base.html`.
- App runs on port 5001 (`app.run(debug=True, port=5001)`), not Flask's default 5000.
