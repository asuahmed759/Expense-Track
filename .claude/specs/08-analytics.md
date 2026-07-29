# Spec: Analytics

## Overview

Adds an "Analytics" section to Spendly, accessible only to logged-in users. For
this step it is a "coming soon" placeholder page — matching an approved Figma
design exactly — that previews the future Advanced Analytics feature. It
introduces the `/analytics` route, a nav entry with active-state highlighting,
and a new template, following the same auth and layout conventions as the
existing `/profile` route.

## Depends on

Steps 1–3 (database setup, registration, login/logout) — the route reuses the
existing `session["user_id"]` auth check, the same pattern used by `/profile`.

## Routes

- `GET /analytics` — renders the Advanced Analytics "coming soon" page —
  logged-in only. If no `session["user_id"]`, redirect to `/login` (same
  pattern as `profile()` in `app.py`).

## Database changes

No database changes.

## Templates

- **Create:** `templates/analytics.html` — extends `base.html`; renders the
  "coming soon" card (icon badge, "Coming Soon" pill, heading, description,
  decorative pagination dots, footer line) reproduced from the Figma design
  at node `3:4` (file `DiP9DZMF0uKlzmIuFbV9Ki`).
- **Modify:** `templates/base.html` — add an "Analytics" link inside the
  existing `{% if session.get("user_id") %}` nav block (before "Profile"),
  and give the active nav link an `active` class based on
  `request.endpoint`.

## Files to change

- `app.py` — add the `analytics()` view function.
- `templates/base.html` — nav link + active-state class.
- `static/css/style.css` — new rules for the analytics page layout (gradient
  background, coming-soon card, icon container, badge, pagination dots) and
  for `.nav-links a.active`. New one-off colors from the Figma design (the
  page background gradient and the two soft accent-orb tints) are added as
  new CSS custom properties in `:root`, following the file's existing
  variable pattern — never hardcoded inline. The icon container / badge /
  center pagination dot reuse the existing `--accent` token (`#1a472a`),
  which is visually equivalent to the design's `#1b3b32` and keeps the page
  on the same brand color as the rest of the app.

## Files to create

- `templates/analytics.html`
- `static/img/analytics/bg-orb-top.svg`
- `static/img/analytics/bg-orb-bottom.svg`
- `static/img/analytics/card-accent-top-right.svg`
- `static/img/analytics/card-accent-bottom-left.svg`
- `static/img/analytics/clock.svg`
- `static/img/analytics/pagination-dots.svg`

(The six SVG assets above are already downloaded from Figma's export API
into the repo, matching the design's decorative blur orbs, clock icon, and
pagination dots exactly.)

## New dependencies

No new dependencies.

## Rules for implementation

- No SQLAlchemy or ORMs.
- Parameterised queries only (n/a — no queries in this feature).
- Passwords hashed with werkzeug (n/a — no auth changes).
- Use CSS variables — never hardcode hex values.
- All templates extend `base.html`.
- Reuse the existing `session.get("user_id")` check for auth — do not
  introduce Flask-Login or any other auth library.
- Reproduce the Figma design exactly (spacing, radii, colors, copy) using the
  downloaded SVG assets — no hand-drawn icons or placeholder shapes.

## Definition of done

- [ ] Visiting `/analytics` while logged out redirects to `/login`.
- [ ] Visiting `/analytics` while logged in renders the coming-soon page
      matching the Figma design (icon, badge, heading, body copy,
      pagination dots, footer line, background gradient + orbs).
- [ ] The nav bar shows an "Analytics" link only when logged in, positioned
      before "Profile".
- [ ] The "Analytics" nav link is visually highlighted (active state) only
      when on `/analytics`, and not highlighted on other pages.
- [ ] No console/template errors when navigating to `/analytics` from the
      nav bar or by direct URL.
- [ ] `pytest` still passes for all existing tests.
