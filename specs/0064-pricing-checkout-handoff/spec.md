# 0064 — Pricing checkout handoff

- **Status:** Draft
- **Area:** WEB
- **Owner:** Terry Ong
- **Created:** 2026-11-29
- **Related:** [0047-auth-flows-and-hardening](../0047-auth-flows-and-hardening/spec.md), [0049-stripe-pass-checkout](../0049-stripe-pass-checkout/spec.md), [0053-frontend-security-hardening](../0053-frontend-security-hardening/spec.md), [0060-landing-site-and-legal](../0060-landing-site-and-legal/spec.md)

## Problem

On `ai-shield.my/pricing`, the 30-Day Pass button links directly to `play.ai-shield.my/plans`. That page renders the same Free and Paid plan comparison again.

- A signed-in Free player sees the same pricing cards twice and must click to buy a second time.
- A visitor who is not signed in sees two `Sign in` buttons on `/plans`, moves to `/auth/login` or `/auth/register`, and then loses purchase intent or returns to `/plans` to click a third time.
- Inside the game site (`play.ai-shield.my`), the main menu hides the `/plans` link from players who are not signed in (`v-if="isLoggedIn"`), so anonymous players cannot view plans or pricing from the menu.

This double pricing step and hidden menu entry add friction and block or drop purchase intent.

## Goals

- Pass purchase intent from the landing pricing page to `apps/web` so a player who already selected the 30-Day Pass does not see the same plan comparison again.
- Route signed-in Free players directly to Stripe Checkout without an extra click.
- Route visitors who are not signed in directly to account creation (with a one-click switch to sign-in), preserve the checkout destination through authentication, and resume Stripe Checkout automatically after sign-in.
- Make `/plans` accessible from the game main menu for players who are not signed in.
- Protect active Paid players from unintended automatic checkout, and prevent back-button redirect loops from Stripe.

## Non-goals

- Guest Stripe Checkout without an account (passes belong to verified player accounts per Spec 0049).
- Changes to `apps/api` billing routes, Stripe session configuration, or webhook handling (`customer_email` and single open session rules already exist in Spec 0049).
- Removing `/plans` as the in-app upgrade and pass-management page (`Upgrade Plan` / `Manage Plan` links in the game stay unchanged).

## Behaviour

### 1. Landing pricing CTA (`apps/landing`)

| Plan card | Target URL |
| --- | --- |
| Free (`free`) | `${playUrl}` |
| 30-Day Pass (`pass`) | `${playUrl}/plans?intent=pass` |

### 2. Checkout handoff on `/plans?intent=pass` (`apps/web`)

When `/plans` loads with `intent=pass`, the page resolves the player session and billing state first, then acts according to the table below:

| Player state | Billing state | Behaviour |
| --- | --- | --- |
| Anonymous (not signed in) | Any | Redirect (`replace: true`) to `/auth/register?next=%2Fplans%3Fintent%3Dpass`. Do not flash the plan cards. |
| Signed in, `free` tier | Billing on | Remove `intent` from the URL (`router.replace({ query: {} })`), show a centered handoff state (`Preparing checkout...`), call `startCheckout()`, verify `isAllowedCheckoutUrl(url)`, and redirect to Stripe. |
| Signed in, `free` tier | Billing off, or checkout error | Remove `intent` from the URL, fall back to the standard `/plans` cards, and show the error toast if checkout failed. |
| Signed in, `paid` tier | Any | Remove `intent` from the URL. Do **not** auto-start checkout. Show the standard `/plans` view with the pass end date and explicit `Extend` button. |

Without `intent=pass`, `/plans` behaves exactly as specified in Spec 0049.

### 3. Auth gate intent preservation (`/auth/register` and `/auth/login`)

- Both auth pages read the `next` query parameter and validate it through a pure allowlist sanitizer (`sanitizeNextPath`).
- Only relative in-app paths that start with `/` and do not start with `//` or contain `\` are accepted. Any external URL, protocol-relative URL, or malformed path is discarded and treated as absent.
- When the validated `next` path targets `/plans?intent=pass`, the auth card shows a short context notice (`Create an account to continue to your 30-Day Pass ($5 one-time).` on register; `Sign in to continue to your 30-Day Pass ($5 one-time).` on login).
- The cross-links between `/auth/register` and `/auth/login`, and the `Sign in` button on the `Check your email` confirmation screen, preserve the validated `next` query parameter.
- After successful sign-in or immediate sign-up (or if the visitor is already signed in on mount), the page navigates (`replace: true`) to the validated `next` path instead of calling `useGoBack('/')`.

### 4. Main menu access to `/plans` (`apps/web`)

| Player state | Main menu link target | Label |
| --- | --- | --- |
| Anonymous (not signed in) | `/plans` | `Plans` |
| Signed in, `free` tier | `/plans` | `Upgrade Plan` (per Spec 0049 `WEB-BILL-007`) |
| Signed in, `paid` tier | `/plans` | `Manage Plan` (per Spec 0049 `WEB-BILL-007`) |

## Acceptance criteria

- **WEB-BILL-009**: Given a visitor loads `/pricing` or `/ms/pricing` on `apps/landing`, then the 30-Day Pass button links to `${playUrl}/plans?intent=pass` and the Free button links to `${playUrl}`.
- **WEB-BILL-010**: Given a signed-in Free player opens `/plans?intent=pass` with billing on, then the page removes `intent` from the URL, starts Stripe Checkout automatically without showing the plan comparison cards, and redirects only to an allowed Stripe checkout URL; if billing is off or checkout fails, the page falls back to the plan cards.
- **WEB-BILL-011**: Given a signed-in Paid player opens `/plans?intent=pass`, then the page removes `intent` from the URL, does not call `startCheckout()`, and renders the active pass view with the end date and `Extend` button.
- **WEB-BILL-012**: Given an anonymous visitor opens `/plans?intent=pass`, then the page redirects to `/auth/register?next=%2Fplans%3Fintent%3Dpass` without showing the plan comparison cards, and `/auth/register` and `/auth/login` display a 30-Day Pass checkout context notice when `next` targets `/plans?intent=pass`.
- **WEB-BILL-013**: Given `/auth/register` or `/auth/login` receives a `next` query parameter, then valid relative in-app paths are preserved across the login/register toggle and the email-confirmation `Sign in` link and used as the post-authentication redirect, while external or protocol-relative URLs (such as `https://evil.example` or `//evil.example`) are rejected and ignored.
- **WEB-BILL-014**: Given an anonymous player opens the main menu on `play.ai-shield.my`, then the menu includes a `Plans` link to `/plans` (while signed-in Free and Paid players keep `Upgrade Plan` and `Manage Plan` per `WEB-BILL-007`).

## Security & privacy considerations

- **Open redirect prevention (fail-closed):** `next` is validated by `sanitizeNextPath()` before any navigation or link generation. Absolute URLs, protocol-relative URLs (`//...`), backslashes (`/\...`), and control characters are rejected and fall back to default navigation (`/`).
- **Checkout URL allowlist:** Automatic checkout uses the existing `isAllowedCheckoutUrl()` guard from Spec 0053 so the browser only leaves the site for `https://checkout.stripe.com`.
- **No accidental charges:** Active Paid players are never auto-redirected to Stripe. Stripping `intent` with `router.replace` before redirecting prevents browser Back navigation from re-triggering checkout.
- **No cookies on root domain:** `apps/landing` continues to set no authentication or session cookies.

## Evaluation impact

None. No change to `packages/engine`.

## Open questions

None.
