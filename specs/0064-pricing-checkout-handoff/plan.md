# 0064 — Pricing checkout handoff: implementation plan

- **Spec:** [spec.md](spec.md)

## Approach

This change spans `apps/landing` and `apps/web` only. No backend, database, or OpenAPI contract changes are required.

1. **`apps/landing/app/pages/pricing.vue`**
   - Update the `pass` plan CTA target from `${playUrl.value}/plans` to `${playUrl.value}/plans?intent=pass`.
2. **`apps/web/app/utils/navigation.ts`**
   - Add pure helpers `sanitizeNextPath(raw)` and `isPassCheckoutIntentPath(path)` so redirect validation and intent detection are unit-tested without DOM coupling.
3. **`apps/web/app/pages/plans.vue`**
   - Detect `route.query.intent === 'pass'` before rendering the plan cards.
   - While resolving session and billing flags for an intent handoff, render a minimal centered handoff state (`Preparing checkout...`) instead of the duplicate `<UPricingPlans>` grid.
   - Once resolved:
     - Anonymous -> `navigateTo({ path: '/auth/register', query: { next: '/plans?intent=pass' } }, { replace: true })`.
     - Signed-in `free` + `billingEnabled` -> `router.replace({ query: {} })`, then invoke `buyPass()`. On error, exit handoff mode so the standard `/plans` view and error toast appear.
     - Signed-in `paid` or `!billingEnabled` -> `router.replace({ query: {} })`, exit handoff mode, and show the standard `/plans` view.
4. **`apps/web/app/pages/auth/register.vue` and `apps/web/app/pages/auth/login.vue`**
   - Compute `nextPath = computed(() => sanitizeNextPath(route.query.next))`.
   - Pass `nextPath` to the cross-links (`/auth/login`, `/auth/register`, and the `Check your email` `Sign in` button).
   - Render a subtle `<UAlert>` context banner inside the auth card when `isPassCheckoutIntentPath(nextPath.value)` is true.
   - After successful authentication (or if already signed in on mount), call `navigateTo(nextPath.value, { replace: true })` when `nextPath.value` is present; otherwise keep the existing `goBack('/')` / `navigateTo('/', { replace: true })` behaviour.
5. **`apps/web/app/pages/index.vue`**
   - Remove `v-if="isLoggedIn"` from the `/plans` menu button and label it `isPaid ? 'Manage Plan' : isLoggedIn ? 'Upgrade Plan' : 'Plans'` so anonymous players can open `/plans` from the game main menu.

## Interfaces

```ts
// apps/web/app/utils/navigation.ts
export function sanitizeNextPath(raw: unknown): string | null
export function isPassCheckoutIntentPath(path: string | null): boolean
```

No breaking changes to existing HTTP routes or public APIs.

## Boundaries check

- [x] `packages/engine` still imports nothing from web frameworks, databases or `shield_api`
- [x] `apps/web` still talks to the backend only through the published OpenAPI contract
- [x] New configuration is documented in `docs/reference/configuration.md` (none added)

## Alternatives considered

| Option | Why not |
| --- | --- |
| Direct guest Stripe Payment Link from `ai-shield.my` | Passes belong to verified player accounts (`PassDesk` enforces one open session per account and webhook fulfilment by account). Guest checkout risks email mismatches and support overhead. |
| Dedicated `/checkout/pass` route in `apps/web` | Duplicates session/billing loading, error handling, and fallback UI already owned by `/plans`. Using `/plans?intent=pass` keeps one canonical billing entry point and falls back cleanly to `/plans` when billing is off or a player is already Paid. |
| Defaulting unauthenticated visitors to `/auth/login` instead of `/auth/register` | Most visitors clicking the marketing pricing page do not have an account yet. Landing on `/auth/register` with a one-click `Sign in` link (that preserves `next`) reduces friction for new buyers while keeping existing players one click away. |

## Risks and rollback

- **Risk:** Browser Back from Stripe Checkout re-triggers auto-checkout if `intent=pass` remains in the URL.
  - **Mitigation:** Strip `intent` with `router.replace({ query: {} })` before calling `startCheckout()`.
- **Risk:** Open redirect via crafted `next` query parameter.
  - **Mitigation:** Strict `sanitizeNextPath()` allowlist rejecting external hosts, `//`, backslashes, and control characters, covered by unit tests (`WEB-BILL-013`).
- **Rollback:** Revert the CTA query parameter in `apps/landing/app/pages/pricing.vue` and the handoff branch in `apps/web/app/pages/plans.vue`; `/plans` immediately returns to its previous behaviour.
