# Spec: Date Filter for Profile Page

## Overview

The `/profile` page currently always shows a user's all-time summary stats,
recent transactions, and category breakdown (Step 6). This step adds an
optional date-range filter so a user can narrow all three sections down to a
specific window (e.g. this month, or a custom range) without leaving the
page. The filter is expressed as query-string parameters on the existing
`GET /profile` route, so the filtered view is bookmarkable and shareable.

## Depends on

- Step 1: Database setup (`expenses.date` column, `get_db()`)
- Step 2: Registration
- Step 3: Login / Logout (`session["user_id"]`)
- Step 4: Profile page static UI
- Step 6: Backend connection (`database/queries.py` helpers wired into `/profile`)

## Routes

- `GET /profile` — modified — accepts optional `start_date` and `end_date`
  query parameters (`YYYY-MM-DD`). When present and valid, summary stats,
  transaction history, and category breakdown are scoped to expenses with
  `date BETWEEN start_date AND end_date` (inclusive). When absent, behavior
  is unchanged (all-time data). Access level: logged-in only (existing
  redirect-to-login behavior is unchanged).

## Database changes

No database changes. `expenses.date` is already a `TEXT` column storing
`YYYY-MM-DD` strings, which supports lexicographic `BETWEEN`/range comparison
directly.

## Templates

- **Create:** none
- **Modify:** `templates/profile.html`
  - Add a filter form (GET, action=`/profile`) above the summary stats with
    `start_date` and `end_date` date inputs, an "Apply" submit button, and a
    "Clear" link back to `/profile` with no query string.
  - Inputs must retain the submitted values (`value="{{ filters.start_date }}"`)
    so the form reflects the active filter after submit.
  - When a filter is active and it produces no matching expenses, the
    existing "No transactions yet" / "No expenses recorded yet." empty
    states are reused — no new empty-state copy needed.

## Files to change

- `app.py` — `profile()` view: read `start_date`/`end_date` from
  `request.args`, validate them (well-formed `YYYY-MM-DD`, and
  `start_date <= end_date` when both are present), pass them through to the
  three `database.queries` helpers, and pass a `filters` dict
  (`start_date`, `end_date`, `error`) to the template.
- `database/queries.py` — add optional `start_date=None, end_date=None`
  keyword arguments to `get_summary_stats`, `get_recent_transactions`, and
  `get_category_breakdown`. When provided, append a parameterised
  `AND date >= ?` / `AND date <= ?` clause to each query's `WHERE`.
- `templates/profile.html` — add the filter form described above.
- `static/css/style.css` — style the new filter form using existing CSS
  variables (match `profile-card` spacing/colors); no hardcoded hex values.

## Files to create

No new files.

## New dependencies

No new dependencies.

## Rules for implementation

- No SQLAlchemy or ORMs — raw `sqlite3` only via `get_db()`
- Parameterised queries only — never string-format values into SQL, including
  the new date-range clauses
- Passwords hashed with werkzeug (unaffected by this step, carried forward)
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- Invalid or malformed `start_date`/`end_date` (bad format, or
  `start_date > end_date`) must not raise an exception — fall back to
  unfiltered (all-time) data and surface `filters.error` in the template
- Filtering must never leak another user's expenses — every query stays
  scoped by `user_id` in addition to the new date range

## Definition of done

- [ ] Visiting `/profile` with no query string shows the same all-time data
      as before this step (no regression)
- [ ] Visiting `/profile?start_date=<a date after all seed expenses>&end_date=<same or later>`
      shows $0.00 total spent, 0 transactions, and an empty category
      breakdown
- [ ] Visiting `/profile?start_date=<X>&end_date=<Y>` covering a subset of
      the 8 seeded expenses shows only the matching transactions, and
      `total_spent`/`transaction_count`/`top_category` reflect only that
      subset
- [ ] The `start_date` and `end_date` inputs on the page show the values
      that were submitted, after the page reloads
- [ ] Submitting `start_date` after `end_date` does not crash the page and
      falls back to showing all-time data
- [ ] Clicking "Clear" returns to `/profile` with no filter applied
