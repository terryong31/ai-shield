# Cut a release

This guide tells you how to release a new version of ai-shield (spec 0062).

A release has one version for the full product, in the form `vMAJOR.MINOR.PATCH`.
CI creates the tag and the GitHub Release after the release commit is on `main`.
You do not create tags yourself.

## Before you start

- Make sure that `## [Unreleased]` in `CHANGELOG.md` has one or more entries.
- Make sure that your working tree is clean.
- Use a branch. Do not use `main`.

## Select the version

Read the pull request titles since the last tag. Then use this table:

| Changes since the last release | Increase | Example |
| --- | --- | --- |
| A breaking change to the HTTP contract, or a removed player feature (`feat!`, `BREAKING CHANGE`) | MAJOR | `1.4.2` to `2.0.0` |
| A new player-visible feature (`feat`) | MINOR | `1.4.2` to `1.5.0` |
| Only fixes, performance, docs or internal work | PATCH | `1.4.2` to `1.4.3` |

## Write the landing entries

Write one file for each language. Use today's date in the two files.

- `apps/landing/content/en/changelog/vX.Y.Z.md`
- `apps/landing/content/ms/changelog/vX.Y.Z.md`

Each file has this form:

```markdown
---
version: vX.Y.Z
date: 2026-12-02
badge: Performance
title: Faster promo video and release history
---
A short summary for players. Write it in English in `en/` and in Bahasa Malaysia in `ms/`.
```

Commit the two files.

## Prepare the release

Run this command with your version:

```bash
mise run release 1.3.0
```

The command does these steps:

1. It changes `## [Unreleased]` to `## [1.3.0] - <today>`.
2. It adds a new empty `## [Unreleased]` above that section.
3. It makes the commit `chore(release): v1.3.0`.

If a check fails, the command shows the cause and changes no file. For example, it
stops if a landing entry is missing or has a different date.

## Merge the release

1. Push your branch.
2. Open a pull request with the title `chore(release): v1.3.0`.
3. Merge the pull request after CI passes.

The `Release` workflow then creates tag `v1.3.0` on the merge commit and a GitHub
Release. The release notes have the English summary, the `CHANGELOG.md` section and a
link to compare with the previous tag. If the tag exists, the workflow does nothing.

## Keep the sources in sync

`mise run release:check` compares `CHANGELOG.md` with the landing entries. It is part
of `mise run check` and of CI. A pull request fails if the two sources do not agree.

## Backfill the first versions (one time)

The owner does this step one time, after the merge of spec 0062:

```bash
mise run release:backfill
```

It creates tags and Releases for `v1.0.0`, `v1.1.0` and `v1.2.0` on the commits that
shipped them. It skips a tag that exists. Examine the three Releases on GitHub. Then
turn on immutable releases in the repository settings.
