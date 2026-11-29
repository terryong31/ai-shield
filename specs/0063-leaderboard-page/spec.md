# 0063 — Leaderboard page

- **Status:** Implemented
- **Area:** WEB
- **Owner:** terryong31
- **Created:** 2026-11-29
- **Related:** [0028 instant leaderboard](../0028-instant-leaderboard/spec.md), [0044 leaderboard read scaling](../0044-leaderboard-read-scaling/spec.md), [0049 Stripe pass checkout](../0049-stripe-pass-checkout/spec.md)

## Problem

The main menu (`/`) shows the menu and the difficulty leaderboard on one
screen. On a phone the two parts stack, so the menu shares the screen with a
table and the page looks crowded. On a desktop the leaderboard fills the right
panel, so the menu cannot use that space for anything else.

## Goals

- The leaderboard has its own page, `/leaderboard`, that all players can open
  from the main menu.
- On a phone, the main menu shows only the menu.
- On a desktop, the right panel of the main menu shows a decorative animated
  background, so the page does not look empty. The panel is a placeholder
  that a later spec can fill with content.

## Non-goals

- New leaderboard data, filters (for example friends) or API changes. The
  gateway contract does not change.
- Content in the right panel. This spec adds only the background.
- Changes to the leaderboard rules of specs 0028 and 0044 (polling, cache,
  own row, server render). They move to the new page without change.

## Behaviour

| Screen | `/` (main menu) | `/leaderboard` |
| --- | --- | --- |
| Phone (below `lg`) | Menu only, centred in the full screen | Back button, title, difficulty toggle, table |
| Desktop (`lg` and up) | Menu on the left (30%), animated background on the right (70%) | Same as phone, centred, at most `max-w-2xl` |

Main menu items, in order: `Play Game`, the sign-in or plans items of spec
0049, `Leaderboard`, `Settings`, `Sign out` (when signed in).

The animated background is CSS only: the existing grid and glow of the panel,
with a slow drift (one loop takes at least 20 s). It has no text, links or
controls, and screen readers skip it. When the player asks for reduced motion,
the background does not move.

The main menu no longer loads leaderboard data. `/leaderboard` loads and
refreshes it with the rules of specs 0028 and 0044.

## Acceptance criteria

- **WEB-LPAGE-001**: Given `/leaderboard`, then it shows a `Back` button that returns to `/`, the heading `Leaderboard`, the `Easy` / `Medium` / `Hard` toggle and the leaderboard table, and its SEO title is `Leaderboard`.
- **WEB-LPAGE-002**: Given the main menu, then every player (signed in or not) sees a `Leaderboard` item that links to `/leaderboard`, and the main menu does not render the leaderboard table or call `useLeaderboard()`.
- **WEB-LPAGE-003**: Given `/leaderboard`, then the leaderboard behaviour of WEB-SCORE-001, WEB-SCORE-003, and WEB-LBOARD-005 to WEB-LBOARD-021 applies there instead of on `/`, and the tests for those criteria read the new page.
- **WEB-LPAGE-004**: Given the main menu on a screen `lg` or wider, then the right panel shows an animated background that is `aria-hidden="true"`, has no text or focusable element, uses CSS animation only (no script and no new dependency), and one loop takes at least 20 s.
- **WEB-LPAGE-005**: Given `prefers-reduced-motion: reduce`, then the background of WEB-LPAGE-004 does not animate.
- **WEB-LPAGE-006**: Given a screen narrower than `lg`, then the main menu shows only the menu, centred, with no second panel and no page scroll.
- **WEB-LPAGE-007**: Given the public files, then `/leaderboard` is in `sitemap.xml` and `llms.txt` and in the canonical-URL allowlist of `app.vue`, and `robots` is `index, follow` on the page.

## Security & privacy considerations

No new data or endpoint. The page shows the same public leaderboard rows as
before (display names and scores). The animation adds no script, so the
Content-Security-Policy does not change.

## Evaluation impact

None. No engine or scoring change.

## Open questions

- None.

## Verification

### 2026-11-29 · commit deb73f9 (+ uncommitted changes)

- Criteria: WEB-LPAGE-001, WEB-LPAGE-002, WEB-LPAGE-003, WEB-LPAGE-004, WEB-LPAGE-005, WEB-LPAGE-006, WEB-LPAGE-007
- Red: 7 failing test(s) before implementation (`leaderboard page (spec 0063) [WEB-LPAGE-001] shows Back, the heading, the difficulty toggle and the table on /leaderboard`, `leaderboard page (spec 0063) [WEB-LPAGE-002] links every player to /leaderboard from a main menu that has no table`, `leaderboard page (spec 0063) [WEB-LPAGE-003] loads, polls and refreshes the leaderboard on the new page`)
- Green: 7 passing test(s)
- Gate: `mise run check` passed
