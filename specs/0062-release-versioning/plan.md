# 0062 — Release versioning: implementation plan

- **Spec:** [spec.md](spec.md)

## Approach

One new Python script, `scripts/release.py`, holds all release logic, so it is tested
with pytest like the other repo tools (`scripts/tests/`). It has four subcommands:

| Subcommand | mise task | Runs where |
| --- | --- | --- |
| `prepare <x.y.z>` | `release` | Locally, on a branch |
| `check` | `release:check` (added to `check`) | Locally and in CI |
| `publish` | none (called by the workflow) | `.github/workflows/release.yml` on `main` |
| `backfill` | `release:backfill` | Locally, once, by the owner |

The script parses `CHANGELOG.md` headings with a regular expression
(`^## \[(\d+\.\d+\.\d+)\] - (\d{4}-\d{2}-\d{2})$`). It parses the landing front matter
(four flat `key: value` lines) by hand. PyYAML is only a transitive dependency in
`uv.lock`, and this spec adds no new dependency. Git and GitHub calls go through small
`Git` / `GitHub` protocols, so tests use fakes and need no network.

`publish` decides what to do and returns a plan (`NoOp` or `CreateRelease(tag, sha,
title, notes)`). The workflow runs `release.py publish --write-notes notes.md`, then
`gh release create "$TAG" --target "$SHA" --title "$TITLE" --notes-file notes.md --latest`
only when the plan is not `NoOp`. Tests cover the decision; the workflow only wires it.

The landing site gets two Nuxt Content collections, `changelog_en` and `changelog_ms`
(`type: 'page'`, source `{en,ms}/changelog/*.md`), with a Zod schema for `version`,
`date`, `badge` and `title`. The existing `legal_en` / `legal_ms` collections exclude
`changelog/**`. `pages/changelog.vue` queries the collection for the current locale,
sorted by `date` then `version`, both descending. `app/data/changelog.ts` is removed,
and the three existing entries become six Markdown files.

## Interfaces

```python
# scripts/release.py
@dataclass(frozen=True, order=True)
class Version:
    major: int
    minor: int
    patch: int

def parse_version(text: str) -> Version: ...
def released_versions(changelog: str) -> list[tuple[Version, date]]: ...
def landing_entries(root: Path) -> dict[str, dict[Version, LandingEntry]]: ...
def check(root: Path) -> list[str]: ...  # empty list means in sync
def prepare(root: Path, version: Version, today: date, git: Git) -> None: ...
def plan_publish(root: Path, sha: str, git: Git) -> NoOp | CreateRelease: ...
def release_notes(root: Path, version: Version, previous: Version | None) -> str: ...
```

`mise.toml`: `release`, `release:check`, `release:backfill`; `check` depends on `release:check`.

No HTTP contract, engine or database change.

## Boundaries check

- [x] `packages/engine` still imports nothing from web frameworks, databases or `shield_api` (not touched)
- [x] `apps/web` still talks to the backend only through the published OpenAPI contract (not touched)
- [x] New configuration is documented in `docs/reference/configuration.md` (none; the tasks go in `docs/reference/cli-and-tasks.md`)
- [ ] CI change (`release.yml`, `check` gains `release:check`): owner approval needed per `AGENTS.md`

## Alternatives considered

| Option | Why not |
| --- | --- |
| release-please (Release PR bot) | Generates `CHANGELOG.md` from commits and rewrites it, which breaks the hand-written STE rule. Knows nothing about the bilingual landing entries. |
| semantic-release | Releases on every merge with no human choice of version, and also generates the changelog. |
| Changesets | Built for many npm packages; this repo has one product version and Python packages. |
| GitHub auto-generated release notes | Lists PR titles, not player-facing text; still leaves the landing page out of sync. |
| Landing reads releases from the GitHub API at build time | Adds a network call to the build and has no Bahasa Malaysia text. |
| Tag locally in `mise run release` and push the tag | Tags could point at unreviewed commits, and `AGENTS.md` forbids pushing to `main`. |

## Risks and rollback

- **Wrong backfill commit:** a tag on the wrong commit. Before immutable releases are on, delete the Release and tag and re-run `release:backfill`. Turn on immutable releases only after the backfill is checked.
- **Workflow fails after merge:** nothing is created (fail closed). Fix and re-run with `workflow_dispatch`; DEV-REL-007 makes re-runs safe.
- **Landing content migration breaks `/changelog`:** WEB-LAND-004 and WEB-LAND-005 tests and the a11y audit cover it. Roll back by reverting the PR; Vercel redeploys `main`.
