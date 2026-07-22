# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

"Spendly" — an expense tracker built with Flask, structured as a step-by-step student project. Route
handlers and `database/db.py` contain placeholder comments (e.g. `# Students will write this file in
Step 1 — Database Setup`, `"Add expense — coming in Step 7"`) marking work that is intentionally
unimplemented. When asked to "continue" or "implement the next step," check these placeholders first —
they describe the expected shape of the solution before you design your own.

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
  object (no blueprints). Routes are split into two groups by comment banner:
  - Implemented routes render Jinja templates from `templates/` (`landing`, `register`, `login`,
    `terms`, `privacy`).
  - Placeholder routes (`/logout`, `/profile`, `/expenses/add`, `/expenses/<int:id>/edit`,
    `/expenses/<int:id>/delete`) return bare strings naming the step they belong to. `app.py` does
    not yet import `database/db.py` — wiring that up is part of the unimplemented Step 1 work.
- `database/db.py` — currently just a spec comment, no code. Intended contract per that comment:
  - `get_db()` — SQLite connection with `row_factory` and foreign keys enabled.
  - `init_db()` — creates tables with `CREATE TABLE IF NOT EXISTS`.
  - `seed_db()` — inserts sample dev data.
- `templates/base.html` — shared layout (nav + footer) all other templates extend via Jinja blocks
  (`title`, `head`, `content`, `scripts`). Nav/footer links use `url_for()` against the route
  functions in `app.py`, so renaming a route function requires updating any `url_for()` calls, not
  just the URL string.
- `static/css/style.css`, `static/js/main.js` — global styles/scripts shared across all pages via
  `base.html`.
- App runs on port 5001 (`app.run(debug=True, port=5001)`), not Flask's default 5000.
