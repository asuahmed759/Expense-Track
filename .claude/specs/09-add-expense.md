# Spec: Add Expense

## Overview

Replaces the `/expenses/add` placeholder stub with a real feature: a form
page where a logged-in user can record a new expense (amount, category,
date, optional description), which is validated and inserted into the
`expenses` table, then reflected immediately on their `/profile` page.
This is the first of the three expense-management routes (`add`, `edit`,
`delete`) called out in `CLAUDE.md` as Steps 8+, and the first route in the
app that writes user-submitted data (rather than just auth credentials) to
the database.

## Depends on

Steps 1–7 (database setup, registration, login/logout, profile page with
live DB-backed stats/transactions/category breakdown, and the profile
date-range filter). Reuses the existing `session["user_id"]` auth check
(same pattern as `profile()`), the existing `expenses` table schema from
`database/db.py`, and the existing `CATEGORIES` list in `database/db.py` as
the fixed set of valid categories.

## Routes

- `GET /expenses/add` — renders the add-expense form, pre-filled with
  today's date — logged-in only. If no `session["user_id"]`, redirect to
  `/login` (same pattern as `profile()`).
- `POST /expenses/add` — validates form input and inserts a new row into
  `expenses` scoped to `session["user_id"]`, then redirects to `/profile`
  on success. On validation failure, re-renders the form with an `error`
  message and the submitted values preserved (same pattern as
  `register()`/`login()`) — logged-in only, same redirect-if-unauthenticated
  behavior as the `GET`.

Both methods live on the same view function, replacing the current
`add_expense()` stub (`@app.route("/expenses/add", methods=["GET", "POST"])`).

## Database changes

No schema changes. The `expenses` table (`database/db.py`) already has the
columns this feature needs: `user_id`, `amount`, `category`, `date`,
`description`, `created_at` (auto). No new tables, columns, or constraints.

## Validation rules

- `amount` — required; must parse as a positive number (> 0); reject
  non-numeric input, zero, and negative values.
- `category` — required; must be one of `database.db.CATEGORIES` (Food,
  Transport, Bills, Health, Entertainment, Shopping, Other) — reject
  anything else rather than trusting the submitted value, even though the
  form renders a `<select>`.
- `date` — required; must match `YYYY-MM-DD` and be a real calendar date
  (reuse the existing `DATE_RE` pattern and `datetime.strptime` validation
  approach already used in `app.py`'s `_parse_filter_dates`). No restriction
  on past vs. future dates.
- `description` — optional; free text, stripped of leading/trailing
  whitespace; stored as `NULL`/empty when omitted.

## Templates

- **Create:** `templates/add_expense.html` — extends `base.html`; a form
  card styled consistently with `auth-card`/`profile-card` (reuse
  `form-group`/`form-input`/`btn-primary`/`auth-error` classes already
  defined in `static/css/style.css` rather than introducing new ones).
  Fields: amount (number input), category (`<select>` populated from
  `CATEGORIES`), date (date input, defaulting to today), description (text
  input, optional).
- **Modify:** `templates/base.html` — add an "Add Expense" nav link inside
  the existing `{% if session.get("user_id") %}` block (next to
  "Profile"), with the same `active`-class pattern used for other nav
  links.

## Files to change

- `app.py` — replace the `add_expense()` stub with the real `GET`/`POST`
  view; add a `_parse_expense_form()`-style private helper (following the
  existing `_parse_filter_dates`/`_build_*` naming convention) to validate
  form input and return `(amount, category, date, description, error)`.
- `database/db.py` — add an `add_expense(user_id, amount, category, date,
  description)` helper next to `create_user()`, following the same
  connect/execute/commit/close pattern, using a parameterised `INSERT`.
- `templates/base.html` — nav link.

## Files to create

- `templates/add_expense.html`

## New dependencies

No new dependencies.

## Rules for implementation

- No SQLAlchemy or ORMs.
- Parameterised queries only.
- Passwords hashed with werkzeug (n/a — no auth changes).
- Use CSS variables — never hardcode hex values.
- All templates extend `base.html`.
- Reuse the existing `session.get("user_id")` check for auth — do not
  introduce Flask-Login or any other auth library.
- Validate `category` against `database.db.CATEGORIES` server-side — never
  trust the submitted form value even though it comes from a `<select>`.
- Always insert `user_id` from `session["user_id"]`, never from a client-
  submitted field, so a user can only ever create expenses for themselves.
- Follow the existing `_build_*`/`_parse_*` helper pattern in `app.py`
  rather than inlining validation/formatting logic directly in the view.

## Definition of done

- [ ] Visiting `/expenses/add` while logged out redirects to `/login`.
- [ ] Visiting `/expenses/add` while logged in renders the form with the
      date field defaulted to today.
- [ ] Submitting valid values (positive amount, valid category, valid date)
      creates a new row in `expenses` for the logged-in user and redirects
      to `/profile`, where it appears in Recent Transactions and is
      reflected in the summary stats and category breakdown.
- [ ] Submitting a non-numeric or zero/negative amount re-renders the form
      with an error and no row is inserted.
- [ ] Submitting a category outside `CATEGORIES` (e.g. via a crafted
      request) is rejected and no row is inserted.
- [ ] Submitting an invalid or malformed date is rejected and no row is
      inserted.
- [ ] Submitting with description omitted still succeeds.
- [ ] The nav bar shows an "Add Expense" link only when logged in.
- [ ] `pytest` still passes for all existing tests.
