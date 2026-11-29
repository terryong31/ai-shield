# 0062 — Release versioning and GitHub Releases synced with the landing changelog

- **Status:** Implemented
- **Area:** DEV | WEB
- **Owner:** Terry Ong
- **Created:** 2026-11-29
- **Related:** [Spec 0060](../0060-landing-site-and-legal/spec.md) (landing `/changelog`, WEB-LAND-004), `CHANGELOG.md`, `.github/workflows/pr-title.yml` (Conventional Commit titles)

## Problem

ai-shield has no release history in git, and its two changelogs disagree.

| Evidence | Fact today |
| --- | --- |
| `git tag` | 0 tags |
| `gh release list` | 0 GitHub Releases |
| `CHANGELOG.md` | Follows Keep a Changelog and SemVer, but every entry since the start is under `## [Unreleased]`. No version heading exists. |
| `apps/landing/app/data/changelog.ts` | Shows players `v1.0.0` (2026-11-20), `v1.1.0` (2026-11-27) and `v1.2.0` (2026-11-28). These versions exist nowhere else. |
| Landing vs git | `v1.0.0` claims the 19-level campaign on 2026-11-20, but the 19-level campaign (spec 0051) merged in `ea6bf79` on 2026-11-28. |
| Package versions | `packages/engine` is `0.1.0`, `apps/api` is `0.2.0`; neither is used for anything a player sees. |

Players, reviewers and agents cannot tell what shipped when, cannot link to a version, and
cannot subscribe to releases on GitHub. Agents have no command to cut a release, so a
release depends on someone remembering every step.

## Goals

- One product version for ai-shield, in Semantic Versioning (`vMAJOR.MINOR.PATCH`).
- One source of truth per audience, kept in sync by tooling and CI:
  - **Developers:** the hand-written `CHANGELOG.md` (Keep a Changelog), one section per version.
  - **Players:** one bilingual landing entry per version, `apps/landing/content/{en,ms}/changelog/vX.Y.Z.md`.
- A GitHub Release for every version, created by CI from those two sources. Nobody writes release notes twice.
- One command, `mise run release <x.y.z>`, that prepares a release and refuses to run when the sources disagree.
- A CI check that fails a pull request when `CHANGELOG.md` and the landing entries disagree.
- Docs that tell agents and humans how to release (`docs/reference/cli-and-tasks.md`, a how-to, `AGENTS.md`).
- Tags and Releases for the three versions players already see (`v1.0.0`–`v1.2.0`), on the commits that really shipped them.

## Non-goals

- Generating `CHANGELOG.md` from commit messages (release-please, semantic-release, git-cliff). `AGENTS.md` requires a hand-written changelog in STE.
- Separate versions per package (`packages/engine`, `apps/api`, `apps/web`, `apps/admin`, `apps/landing`). They deploy together from `main`, and no package is published to PyPI or npm.
- Release assets, build provenance or artifact attestations. ai-shield ships by Vercel deploy, not by downloadable files.
- Pre-release versions (`-rc.1`, `-beta`). Add later if needed.
- Changing deploys. Vercel still deploys `main` on every merge; a release labels a point on `main`, it does not gate a deploy.

## Behaviour

### Version rules

| Change since the last release | Bump | Example |
| --- | --- | --- |
| Breaking change to the public HTTP contract or a removed player feature (`feat!`, `BREAKING CHANGE`) | MAJOR | `1.4.2` → `2.0.0` |
| New player-visible feature (`feat`) | MINOR | `1.4.2` → `1.5.0` |
| Only fixes, performance, docs or internal work (`fix`, `perf`, `refactor`, …) | PATCH | `1.4.2` → `1.4.3` |

The person releasing picks the version from this table. The Conventional Commit PR titles since the last tag show which row applies.

### Sources of truth

`CHANGELOG.md` gets one heading per released version, newest first, under `## [Unreleased]`:

```markdown
## [Unreleased]

## [1.3.0] - 2026-12-02
### Added
- …
```

Each released version has two landing files with the same front matter:

```markdown
---
version: v1.3.0
date: 2026-12-02
badge: Performance
title: Faster promo video and release history
---
Plain-language summary for players (English in `en/`, Bahasa Malaysia in `ms/`).
```

The landing `/changelog` and `/ms/changelog` pages render these files, newest first. Their visible output stays the same as WEB-LAND-004 requires today.

### `mise run release <x.y.z>`

Runs locally, on a branch other than `main`, with a clean working tree.

| Check | Failure message (exit code 1, no file changed) |
| --- | --- |
| Argument is `MAJOR.MINOR.PATCH` (with or without a leading `v`) | `release: "<arg>" is not a version like 1.3.0` |
| Version is greater than the newest version in `CHANGELOG.md` | `release: 1.2.0 is not newer than 1.2.0` |
| `## [Unreleased]` has at least one entry | `release: [Unreleased] is empty; nothing to release` |
| Current branch is not `main` | `release: run this on a branch, not main` |
| Working tree is clean | `release: commit or stash your changes first` |
| `en/changelog/vX.Y.Z.md` and `ms/changelog/vX.Y.Z.md` exist, are valid, and both have today's date | `release: landing entry <path> is missing` / `… has date <d>, expected <today>` |

When all checks pass, the command:

1. Renames `## [Unreleased]` to `## [X.Y.Z] - <today>` and inserts a new empty `## [Unreleased]` above it.
2. Commits the change as `chore(release): vX.Y.Z`.
3. Prints the next steps: push the branch, open a PR titled `chore(release): vX.Y.Z`, merge it.

It does not create tags and does not push. Tags are created only by CI on `main` (see below), so a tag always points at a commit that passed review.

### `mise run release:check` (part of `mise run check`)

Offline. Reads only `CHANGELOG.md` and `apps/landing/content/`.

| Rule | Failure |
| --- | --- |
| Every `## [X.Y.Z] - DATE` heading has an `en` and an `ms` landing file | `release:check: 1.3.0 has no landing entry in ms/` |
| Every landing file has a matching `CHANGELOG.md` heading | `release:check: landing entry v9.9.9 has no CHANGELOG.md section` |
| `version` and `date` match between the heading, the `en` file and the `ms` file | `release:check: v1.3.0 date differs: CHANGELOG 2026-12-02, ms 2026-12-01` |
| Versions are valid SemVer, unique, and strictly descending in `CHANGELOG.md` | `release:check: 1.2.0 appears after 1.1.0` |
| `title`, `badge` and body are not empty in both languages | `release:check: v1.3.0 ms title is empty` |

### Release workflow (`.github/workflows/release.yml`)

Runs on every push to `main` and on manual dispatch.

1. Finds the newest `## [X.Y.Z]` heading in `CHANGELOG.md`.
2. If tag `vX.Y.Z` already exists, it stops with success and changes nothing.
3. Otherwise it creates tag `vX.Y.Z` on the pushed commit and a GitHub Release named `vX.Y.Z — <en title>`. The release notes are:
   - the English landing summary,
   - the `CHANGELOG.md` section for `X.Y.Z`,
   - a compare link from the previous tag.
4. The previous release stays as it is; the new one is marked Latest.

The workflow has `contents: write` only in its release job, pins every action to a commit SHA, and uses the built-in `GITHUB_TOKEN`.

### Backfill

A one-time `mise run release:backfill` creates tags and Releases for the versions players already see, on the commits listed in the accepted answer to open question 1. It skips a version whose tag exists. The landing dates change to match those commits.

## Acceptance criteria

- **DEV-REL-001**: Given `## [Unreleased]` has entries, the branch is not `main`, the tree is clean, and both landing files for `1.3.0` exist with today's date, when `mise run release 1.3.0` runs, then `CHANGELOG.md` has `## [Unreleased]` (empty) followed by `## [1.3.0] - <today>` holding the former entries, one commit `chore(release): v1.3.0` exists, and no tag is created.
- **DEV-REL-002**: Given an invalid argument, a version not newer than the newest released version, an empty `[Unreleased]`, the `main` branch, or a dirty tree, when `mise run release` runs, then it exits `1` with the matching message from the Behaviour table and no file or commit changes.
- **DEV-REL-003**: Given a landing entry for the version is missing in `en` or `ms`, or its date is not today, when `mise run release` runs, then it exits `1`, names the file, and changes nothing.
- **DEV-REL-004**: Given `CHANGELOG.md` and the landing entries agree, when `mise run release:check` runs, then it exits `0`; and given any rule in the `release:check` table is broken, then it exits `1` with that rule's message.
- **DEV-REL-005**: Given `mise run check` runs, then it runs `release:check`, so a pull request that breaks the sync fails CI.
- **DEV-REL-006**: Given a push to `main` whose newest `CHANGELOG.md` version has no tag, when the release workflow runs, then tag `vX.Y.Z` points at the pushed commit and a GitHub Release exists whose body contains the English landing summary, the `CHANGELOG.md` section and a compare link from the previous tag.
- **DEV-REL-007**: Given the newest version's tag already exists, when the release workflow runs again (another push or a re-run), then it creates nothing, moves no tag, and exits successfully.
- **DEV-REL-008**: Given the release workflow file, then `contents: write` is granted only to the release job, the top-level permissions are read-only, and every `uses:` is pinned to a 40-character commit SHA.
- **DEV-REL-009**: Given the backfill mapping in open question 1 is accepted, when `mise run release:backfill` runs, then tags `v1.0.0`, `v1.1.0` and `v1.2.0` and their Releases exist on the mapped commits, and a second run changes nothing.
- **WEB-LAND-005**: Given the landing changelog entries live in `apps/landing/content/{en,ms}/changelog/*.md`, when `/changelog` and `/ms/changelog` render, then they show every entry newest first with version, badge, title, date and summary in that locale, and `apps/landing/app/data/changelog.ts` no longer exists. The WEB-LAND-004 test reads the new source and keeps every one of its assertions.
- **DEV-REL-010**: Given the docs, then `docs/reference/cli-and-tasks.md` lists `release`, `release:check` and `release:backfill`, `docs/how-to/cut-a-release.md` gives the release steps in STE, and `AGENTS.md` lists `mise run release <x.y.z>` under Commands and adds "release cut with `mise run release`" guidance to the Definition of done for user-visible changes.

## Security & privacy considerations

- **Least privilege:** only the release job can write repository contents; every other job stays read-only. No new secret: the built-in `GITHUB_TOKEN` is enough.
- **Supply chain:** actions are pinned by SHA, like the other workflows. The workflow runs only on `main`, so untrusted pull-request code never runs with `contents: write`.
- **No tag moves:** the workflow never deletes or force-updates a tag (DEV-REL-007). After this spec, the owner turns on GitHub **immutable releases** in repository settings, so a published tag and its Release cannot change. This is a manual setting, not a criterion.
- **Untrusted text:** release notes come from files in the reviewed commit. The workflow passes them to `gh release create --notes-file`, never through shell interpolation.
- **Fail closed:** if `release:check` finds a mismatch, CI fails; if the workflow cannot read a source, it fails and creates nothing.
- **Privacy:** no personal data. Release notes are public; they must not name players or include secrets.

## Evaluation impact

None. No engine, scoring or classifier change.

## Open questions

1. **Backfill mapping.** The landing versions do not match the git history. Proposed mapping, with the landing dates corrected to the commit dates:

   | Version | Commit | Date | Why |
   | --- | --- | --- | --- |
   | `v1.0.0` | `f9c41fa` | 2026-11-25 | First complete product: campaign, accounts, leaderboard and paid pass |
   | `v1.1.0` | `ea6bf79` | 2026-11-28 | Campaign v2 (19 levels), privacy export, security hardening |
   | `v1.2.0` | `1277c3c` | 2026-11-28 | Landing site, custom domains, isolated admin console |

   The current `[Unreleased]` entries are then split into these three sections, and the
   work after `1277c3c` stays in `[Unreleased]` for the first real `mise run release`. Accept, or give another mapping.
2. **Package versions.** This spec keeps `packages/engine` (`0.1.0`) and `apps/api` (`0.2.0`) as they are and does not bump `package.json` versions. Alternative: `mise run release` sets every package to the product version. Keep as is, or sync them?
3. **Release cadence.** Release on demand (when a PR with player-visible changes merges), or on a fixed schedule? This spec assumes on demand.

## Verification

### 2026-11-29 · commit 36d28e9 (+ uncommitted changes)

- Criteria: DEV-REL-001, DEV-REL-002, DEV-REL-003, DEV-REL-004, DEV-REL-005, DEV-REL-006, DEV-REL-007, DEV-REL-008, DEV-REL-009, WEB-LAND-005, DEV-REL-010
- Red: 35 failing test(s) before implementation (`scripts/tests/test_release.py::test_prepare_moves_unreleased_into_a_dated_section_and_commits_without_a_tag`, `scripts/tests/test_release.py::test_prepare_accepts_a_leading_v`, `scripts/tests/test_release.py::test_prepare_rejects_bad_versions[1.3-release: "1.3" is not a version like 1.3.0]`)
- Green: 35 passing test(s)
- Gate: `mise run check` passed
