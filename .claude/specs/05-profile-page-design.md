# Spec: Profile Page Design

## Overview

Step 4 shipped a functionally complete but visually plain profile page (user card, stats row,
transaction table, category breakdown) reusing the landing page's `.mock-*` classes as-is. This
step is a pure visual refinement pass over that same page, guided by the new
`.claude/commands/skills/frontend_design/skills.md` design skill (fintech-style cards, 8px spacing
rhythm, restrained accent usage, tabular numeric alignment, row hover states, mobile-safe tables).
Per that skill's own "check what already exists" instruction, this step reuses Spendly's existing
CSS variables (`--ink`, `--paper-card`, `--accent`, `--border`, `--radius-*`, `--font-display`/
`--font-body`) and unicode-glyph icon convention (see `landing.html`'s `.feature-icon`) rather than
introducing the skill's default indigo/emerald palette, 8px-literal spacing tokens, or Lucide
icons — those are the skill's fallback defaults for projects with no existing design system, and
Spendly already has one. No new dependencies, no new routes, no data changes: `app.py`'s hardcoded
`user`/`stats`/`transactions`/`categories` context stays exactly as-is.

## Depends on

- Step 4 — Profile (`/profile` route, `templates/profile.html`, hardcoded context data, the
  `cat-badge-*` / `cat-bar-*` / `bar-w-*` / `.data-table` / `.profile-*` CSS classes)

## Routes

No new routes. `GET /profile` is unchanged (same auth guard, same hardcoded context variables).

## Database changes

No database changes.

## Templates

- **Create:** none
- **Modify:** `templates/profile.html` — same four sections (user card, stats row, transaction
  table, category breakdown), restyled in place:
  - User card: add a unicode-glyph icon or a two-line layout refinement per the skill's card
    composition guidance (generous padding, clear hierarchy) — no new markup sections, no new
    Jinja variables
  - Stats row: keep `.mock-stats`/`.mock-stat` structure, but amount values should render with
    `font-variant-numeric: tabular-nums` (a CSS-only change, no template change needed unless a
    wrapping span is required)
  - Transaction table: right-align the amount column (already done via `.data-table-amount`),
    ensure row hover reads clearly against `--paper-warm`, wrap the table in a horizontally
    scrollable container for narrow viewports
  - Category breakdown: keep the `.mock-bar-row` structure; refine bar-track height/contrast and
    spacing rhythm

## Files to change

- `templates/profile.html` — class/markup tweaks only (see above), no new server-passed variables
- `static/css/style.css` — refine the existing `.profile-*`, `.data-table*`, `.cat-badge-*`,
  `.cat-bar-*` rules added in Step 4: consistent spacing scale, tabular-nums on amount displays,
  a horizontal-scroll wrapper for `.data-table` on narrow viewports, subtle card shadow (matching
  the existing `.mock-card`'s `box-shadow: 0 8px 40px rgba(0,0,0,0.06)` convention — reuse that
  exact value rather than inventing a new one), and any spacing/contrast fixes identified while
  implementing

## Files to create

- None

## New dependencies

No new dependencies. Explicitly not adopting Lucide icons (design-skill default) — Spendly has no
external script dependencies today and this step keeps it that way, per user decision.

## Rules for implementation

- No SQLAlchemy or ORMs
- Parameterised queries only
- Use CSS variables — never hardcode hex values (reuse the existing `:root` tokens; do not add the
  design skill's default indigo/emerald/gray palette)
- All templates extend `base.html`
- No inline styles (`style="..."` attributes), consistent with Step 4's rule — any new visual
  states (hover, focus, responsive) go in `style.css` as classes/media queries
- Reuse existing component classes (`.mock-stats`, `.mock-stat`, `.mock-bar-row`, `.profile-card`,
  `.data-table`, `.cat-badge-*`) rather than duplicating them under new names
- Keep the existing unicode-glyph icon convention (no icon library, no CDN script tags)
- `app.py`'s hardcoded context data (`user`, `stats`, `transactions`, `categories`) must not change
  shape — this is a CSS/markup polish step, not a data or route change

## Definition of done

- [ ] `/profile` still redirects to `/login` when logged out, and returns 200 with the same content
      as before when logged in — no behavioral regression
- [ ] Transaction and category-breakdown dollar amounts render with tabular figures (`font-variant-numeric: tabular-nums`) so digits align vertically down the column
- [ ] The transaction table scrolls horizontally instead of overflowing/breaking layout at a narrow
      viewport (e.g. 375px wide)
- [ ] No hex colour values or inline `style="..."` attributes appear in `profile.html`
- [ ] No new external script/CDN dependencies are added anywhere in the app
- [ ] The page visually reads as one coherent surface with the rest of Spendly (same card border/
      radius/shadow language as `.mock-card`/`.feature-card`/`.auth-card`), not a mismatched style
