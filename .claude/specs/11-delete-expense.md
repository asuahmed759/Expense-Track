# Spec: Delete Expense

## Overview

Replaces the `/expenses/<int:id>/delete` placeholder stub with a real
feature: a control on the profile page's Recent Transactions table that
lets the expense's owner permanently remove it. This is the third and
final expense-management route (`add`, `edit`, `delete`) called out in
`CLAUDE.md` as Steps 8+, and the first route in the app that destructively
removes user data rather than creating or updating it.

## Depends on

Steps 1–10 (database setup, registration, login/logout, profile page with
live DB-backed stats/transactions/category breakdown, the profile
date-range filter, add-expense, and edit-expense). Reuses the existing
`session["user_id"]` auth check, the existing `expenses` table schema, the
`get_expense_by_id()` read helper and the Actions column added to
`templates/profile.html` in Step 10.

## Routes

- `POST /expenses/<int:id>/delete` — deletes the matching row from
  `expenses`, scoped to both `id` and `session["user_id"]`, then redirects
  to `/profile` — logged-in only. If no `session["user_id"]`, redirect to
  `/login`. If the expense does not exist, or exists but belongs to a
  different user, return a 404 (do not reveal whether the id belongs to
  someone else) and do not redirect to `/profile` in that case.

  `GET` is intentionally not supported on this route — deleting via a plain
  link/GET request would let a browser prefetcher or crawler trigger
  deletions unintentionally. The stub's current bare `@app.route(...)` (GET
  by default) is replaced with `methods=["POST"]` only, and the delete
  control in `profile.html` is a `<form>`, not an `<a>`.

## Database changes

No schema changes. No new tables, columns, or constraints.

- Add `delete_expense(expense_id, user_id)` to `database/db.py` (write-side,
  alongside `add_expense`/`update_expense`) — runs a parameterised `DELETE
  FROM expenses WHERE id = ? AND user_id = ?`. Including `user_id` in the
  `WHERE` clause is the actual ownership enforcement at the data layer,
  defense-in-depth alongside the app-layer check in the view. Returns
  `True`/`False` based on whether a row was actually deleted (via
  `cursor.rowcount`), so the view can tell "deleted" apart from "nothing
  matched" without a separate lookup.

## Templates

- **Modify:** `templates/profile.html` — in the Actions column added in
  Step 10, add a small inline delete form next to the existing "Edit" link
  in each transaction row:
  ```html
  <form method="POST" action="{{ url_for('delete_expense', id=tx.id) }}"
        class="inline-form" data-confirm="Delete this expense?">
      <button type="submit" class="btn-ghost btn-danger">Delete</button>
  </form>
  ```
  No new confirmation page — confirmation happens client-side via a
  `data-confirm` attribute wired up in `static/js/main.js`.

## Files to change

- `app.py` — replace the `delete_expense(id)` stub with the real `POST`
  view (`methods=["POST"]`).
- `database/db.py` — add `delete_expense(expense_id, user_id)`.
- `templates/profile.html` — inline delete form per row (see Templates).
- `static/css/style.css` — add a `.btn-danger` class using the existing
  `--danger` CSS variable (already defined for category badges) rather than
  a new hardcoded color, and a minimal `.inline-form` rule so the delete
  form sits inline with the "Edit" link instead of stacking on its own
  line.
- `static/js/main.js` — add a small handler that attaches a `submit`
  listener to every `form[data-confirm]`, showing `confirm(form.dataset
  .confirm)` and calling `event.preventDefault()` if the user cancels.

## Files to create

No new files.

## New dependencies

No new dependencies.

## Rules for implementation

- No SQLAlchemy or ORMs.
- Parameterised queries only.
- Passwords hashed with werkzeug (n/a — no auth changes).
- Use CSS variables — never hardcode hex values (reuse `--danger`).
- All templates extend `base.html` (only `profile.html` is modified here,
  which already does).
- Reuse the existing `session.get("user_id")` check for auth — do not
  introduce Flask-Login or any other auth library.
- Enforce ownership twice: once in the view (404 if the expense doesn't
  exist or isn't owned by `session["user_id"]`) and once in the `DELETE`'s
  `WHERE` clause — never delete a row based on `id` alone.
- Delete must only ever be triggered by `POST`, never `GET` — no route,
  link, or redirect in this feature should allow a `GET` request to delete
  data.
- Keep the confirmation client-side and dependency-free (plain
  `confirm()`), consistent with `static/js/main.js` having no framework or
  build step today.

## Definition of done

- [ ] Submitting `POST /expenses/<id>/delete` while logged out redirects to
      `/login` and the row is not deleted.
- [ ] Submitting `POST /expenses/<id>/delete` for an expense owned by
      another user returns a 404 and the row is not deleted.
- [ ] Submitting `POST /expenses/<id>/delete` for a nonexistent id returns
      a 404.
- [ ] Submitting `POST /expenses/<id>/delete` for your own expense removes
      it from `expenses` and redirects to `/profile`, where it no longer
      appears in Recent Transactions and is no longer reflected in summary
      stats or category breakdown.
- [ ] Sending `GET /expenses/<id>/delete` (e.g. by visiting the URL
      directly) does not delete anything — the route only accepts `POST`.
- [ ] The Recent Transactions table on `/profile` shows a "Delete" button
      per row, and clicking it prompts a confirmation dialog before the
      form submits.
- [ ] `pytest` still passes for all existing tests.
