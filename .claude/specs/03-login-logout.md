# Spec: Login and Logout

## Overview

Wire up the existing `/login` page so it actually authenticates users, and replace the `/logout`
placeholder with a real session-clearing route. Right now `/login` only renders `login.html` with
no `POST` handling, and `/logout` returns the bare string `"Logout — coming in Step 3"`. This step
adds credential verification against the `users` table, starts a session on success, and gives
logged-in users a way to sign out. It builds directly on the `users` table and `get_user_by_email()`
helper from Step 1, and reuses the session pattern introduced in Step 2 (registration).

## Depends on

- Step 1 — Database Setup (`database/db.py`, `users` table, `get_user_by_email()`)
- Step 2 — Registration (`session["user_id"]` pattern, `app.secret_key` configuration)

## Routes

- `POST /login` (added to the existing `/login` route, alongside the current `GET`) — validates
  the submitted email/password against the stored user, starts a session, and redirects to `/` —
  public
- `GET /login` — unchanged behavior, but on a failed `POST` the same view re-renders this template
  with an `error` message and the submitted `email` preserved
- `GET /logout` — clears `session["user_id"]` and redirects to `/` — logged-in (a logged-out user
  hitting this route should just redirect harmlessly, not error)

## Database changes

No database changes. `get_user_by_email(email)` from Step 1/2 already returns the row needed
(`password_hash`) to verify credentials.

## Templates

- **Create:** none
- **Modify:**
  - `templates/login.html` — repopulate the `email` input with `value="{{ email or '' }}"` so a
    validation error doesn't clear the form (matches the pattern already used in
    `templates/register.html`)
  - `templates/base.html` — nav links become conditional on `session.get("user_id")`: show
    "Sign in" / "Get started" when logged out (current behavior), show "Profile" (linking to
    `url_for('profile')`) / "Logout" (linking to `url_for('logout')`) when logged in

## Files to change

- `app.py` — add `methods=["GET", "POST"]` to `/login`, implement credential-check/session logic,
  replace the `/logout` placeholder with real session-clearing logic
- `templates/login.html` — preserve submitted email on error
- `templates/base.html` — conditional nav based on session state

## Files to create

- None

## New dependencies

No new dependencies. `werkzeug.security.check_password_hash` (already installed alongside
`generate_password_hash`) covers password verification; sessions use Flask's built-in `session`.

## Rules for implementation

- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug — verify with `check_password_hash(user["password_hash"], password)`,
  never compare plaintext
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- Validate on the server even though the form has `required`/`type="email"` attributes — never
  trust client-side validation alone
- Use one generic error message ("Invalid email or password.") for both "no such user" and "wrong
  password" cases — never reveal which one failed, so login can't be used to enumerate registered
  emails
- On success, store the user's id in `session["user_id"]` and redirect with
  `redirect(url_for("landing"))`
- `/logout` must call `session.clear()` (or `session.pop("user_id", None)`) and redirect with
  `redirect(url_for("landing"))`; do not require login to hit `/logout` — just make it a no-op
  redirect if no session exists

## Definition of done

- [ ] `GET /login` still renders the empty form
- [ ] Submitting a registered email with the correct password logs the user in, redirects to `/`,
      and sets `session["user_id"]`
- [ ] Submitting an unregistered email shows the generic inline error and does not set a session
- [ ] Submitting a registered email with the wrong password shows the same generic inline error and
      does not set a session
- [ ] On a validation error, the previously entered email is still in the form field
- [ ] Visiting `/logout` while logged in clears the session and redirects to `/`
- [ ] Visiting `/logout` while logged out redirects to `/` without raising an error
- [ ] Nav shows "Sign in" / "Get started" when logged out, and "Profile" / "Logout" when logged in
- [ ] Restarting the app does not affect any existing session behavior or user data
