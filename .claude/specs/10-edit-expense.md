# Spec: Edit Expense

## Overview

Replaces the `/expenses/<int:id>/edit` placeholder stub with a real feature:
a form page, pre-filled with an existing expense's values, that lets the
expense's owner update its amount, category, date, and description. This is
the second of the three expense-management routes (`add`, `edit`, `delete`)
called out in `CLAUDE.md` as Steps 8+, and the first route in the app that
both reads a single user-owned record by id and mutates an existing row
(rather than inserting a new one).

## Depends on

Steps 1–9 (database setup, registration, login/logout, profile page with
live DB-backed stats/transactions/category breakdown, the profile
date-range filter, and add-expense). Reuses the existing
`session["user_id"]` auth check (same pattern as `profile()`/`add_expense()`),
the existing `expenses` table schema from `database/db.py`, the existing
`CATEGORIES` list, and the existing `_parse_expense_form()` helper added in
Step 9.

## Routes

- `GET /expenses/<int:id>/edit` — renders the edit-expense form pre-filled
  with the expense's current values — logged-in only. If no
  `session["user_id"]`, redirect to `/login`. If the expense does not exist,
  or exists but belongs to a different user, return a 404 (do not reveal
  whether the id belongs to someone else).
- `POST /expenses/<int:id>/edit` — validates form input (same rules as
  add-expense) and updates the matching row in `expenses`, scoped to both
  `id` and `session["user_id"]`, then redirects to `/profile` on success. On
  validation failure, re-renders the form with an `error` message and the
  submitted values preserved (same pattern as `add_expense()`). Same
  ownership/404 checks as the `GET`.

Both methods live on the same view function, replacing the current
`edit_expense(id)` stub (`@app.route("/expenses/<int:id>/edit")`) — add
`methods=["GET", "POST"]`.

## Database changes

No schema changes. The `expenses` table (`database/db.py`) already has every
column this feature needs. No new tables, columns, or constraints.

- Add `get_expense_by_id(expense_id)` to `database/queries.py` (read-side,
  alongside `get_user_by_id`) — returns the `sqlite3.Row` for that id, or
  `None` if it doesn't exist. Callers are responsible for checking
  `row["user_id"] == session["user_id"]` before using it (ownership is an
  app-layer check, not baked into this read helper, matching how
  `get_user_by_id` works today).
- Add `update_expense(expense_id, user_id, amount, category, date,
  description)` to `database/db.py` (write-side, alongside `add_expense`) —
  runs a parameterised `UPDATE expenses SET amount = ?, category = ?, date =
  ?, description = ? WHERE id = ? AND user_id = ?`. Including `user_id` in
  the `WHERE` clause is the actual ownership enforcement at the data layer,
  defense-in-depth alongside the app-layer check in the view.

## Templates

- **Create:** `templates/edit_expense.html` — same structure/classes as
  `templates/add_expense.html` (`profile-card`, `form-group`, `form-input`,
  `auth-error`, `btn-primary`), form fields pre-filled with the expense's
  current values instead of empty/today's-date defaults. Submits to
  `url_for('edit_expense', id=expense.id)`.
- **Modify:** `templates/profile.html` — add an "Actions" column to the
  `data-table` in the Recent Transactions section (`<th>Actions</th>` in the
  header row; a matching `<td>` per transaction row with an "Edit" link to
  `url_for('edit_expense', id=tx.id)`, styled with the existing `btn-ghost`
  class). Update the `colspan` on the "No transactions yet" empty-state row
  from `4` to `5` to match the new column count.

## Files to change

- `app.py`:
  - Replace the `edit_expense(id)` stub with the real `GET`/`POST` view.
  - `_build_transaction_history()` — add `id: row["id"]` to each returned
    dict so `profile.html` can link to `edit_expense(id=tx.id)`.
- `database/queries.py` — add `get_expense_by_id(expense_id)`.
- `database/db.py` — add `update_expense(expense_id, user_id, amount,
  category, date, description)`.
- `templates/profile.html` — Actions column (see Templates).

## Files to create

- `templates/edit_expense.html`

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
- Validate `category` against `database.db.CATEGORIES` server-side, same as
  add-expense — never trust the submitted form value.
- Enforce ownership twice: once in the view (404 if `expense["user_id"] !=
  session["user_id"]`) and once in the `UPDATE`'s `WHERE` clause — never
  update a row based on `id` alone.
- Reuse `_parse_expense_form()` from Step 9 rather than duplicating
  validation logic for the edit form.
- Follow the existing `_build_*`/`_parse_*` helper pattern in `app.py`.

## Definition of done

- [ ] Visiting `/expenses/<id>/edit` while logged out redirects to `/login`.
- [ ] Visiting `/expenses/<id>/edit` for an expense owned by another user
      returns a 404.
- [ ] Visiting `/expenses/<id>/edit` for a nonexistent id returns a 404.
- [ ] Visiting `/expenses/<id>/edit` for your own expense renders the form
      pre-filled with that expense's current amount, category, date, and
      description.
- [ ] Submitting valid changes updates the existing row (not a new row) and
      redirects to `/profile`, where the updated values are reflected in
      Recent Transactions, summary stats, and category breakdown.
- [ ] Submitting a non-numeric or zero/negative amount re-renders the form
      with an error and the row is left unchanged.
- [ ] Submitting a category outside `CATEGORIES` is rejected and the row is
      left unchanged.
- [ ] Submitting an invalid or malformed date is rejected and the row is
      left unchanged.
- [ ] Attempting to POST an update for an expense owned by another user
      (e.g. via a crafted request) returns a 404 and leaves that row
      unchanged.
- [ ] The Recent Transactions table on `/profile` shows an "Edit" link per
      row that opens the correct expense's edit form.
- [ ] `pytest` still passes for all existing tests.
