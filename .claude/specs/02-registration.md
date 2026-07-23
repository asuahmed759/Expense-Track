# Spec: Registration

## Overview

Wire up the existing `/register` page so it actually creates accounts. Right now the route only
renders `register.html`; there is no server-side handling of the form submission. This step adds
validation, password hashing, a database insert, and a session so a new user is signed in
immediately after registering. It builds directly on the `users` table created in Step 1 and lays
the session foundation that the Step 3 logout route will rely on.

## Depends on

- Step 1 — Database Setup (`database/db.py`, `users` table)

## Routes

- `POST /register` (added to the existing `/register` route, alongside the current `GET`) —
  validates the submitted name/email/password, hashes the password, inserts the user, starts a
  session, and redirects to `/` — public
- `GET /register` — unchanged behavior, but on a failed `POST` the same view re-renders this
  template with an `error` message and the submitted `name`/`email` preserved

## Database changes

No database changes. The `users` table from Step 1 already has every column registration needs
(`name`, `email`, `password_hash`).

## Templates

- **Create:** none
- **Modify:** `templates/register.html` — repopulate the `name` and `email` inputs with
  `value="{{ name or '' }}"` / `value="{{ email or '' }}"` so a validation error doesn't clear the
  form

## Files to change

- `app.py` — add `methods=["GET", "POST"]` to `/register`, implement validation/insert/session
  logic, set `app.secret_key`
- `database/db.py` — add `get_user_by_email(email)` and `create_user(name, email, password)`
  helpers, following the existing style of `get_db()`/`init_db()`/`seed_db()`

## Files to create

- None

## New dependencies

No new dependencies. `werkzeug.security` (already installed) covers password hashing; sessions use
Flask's built-in `session`, no extra package required.

## Rules for implementation

- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug (`generate_password_hash`, min. 8 characters enforced server-side
  before hashing)
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- Validate on the server even though the form has `required`/`type="email"` attributes — never
  trust client-side validation alone
- Reject duplicate emails with a friendly inline error (`auth-error` block already in the
  template) — check via `get_user_by_email()` before inserting, don't rely on the `UNIQUE`
  constraint throwing
- On success, store the new user's id in `session["user_id"]` and redirect with
  `redirect(url_for("landing"))`
- `app.secret_key` should read from `os.environ.get("SPENDLY_SECRET_KEY")` with a clearly-labeled
  dev-only fallback constant — never commit a production secret

## Definition of done

- [ ] `GET /register` still renders the empty form
- [ ] Submitting valid name/email/password creates one row in `users` with a hashed
      `password_hash` (never the plaintext password)
- [ ] Submitting an email that already exists shows an inline error and does not insert a second
      row
- [ ] Submitting an empty name, malformed email, or password under 8 characters shows an inline
      error and does not touch the database
- [ ] On a validation error, the previously entered name/email are still in the form fields
- [ ] A successful registration redirects to `/` and `session["user_id"]` is set (confirm via a
      new request that would depend on the session)
- [ ] Restarting the app does not duplicate or affect any previously registered user
