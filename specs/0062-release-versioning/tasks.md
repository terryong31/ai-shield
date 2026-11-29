# 0062 — Release versioning: tasks

Run as one SDD cycle (or several, one per slice of IDs). `mise run sdd:done`
ticks the criterion lines automatically.

Before starting: the owner answers the open questions and approves the CI change.

- [ ] `mise run sdd:start 0062 [IDs…]`
- [x] **DEV-REL-004**: write failing test (`release:check` sync rules)
- [x] **DEV-REL-005**: write failing test (`check` depends on `release:check`)
- [x] **WEB-LAND-005**: write failing test (landing changelog from Nuxt Content; move WEB-LAND-004 assertions to the new source)
- [x] **DEV-REL-001**: write failing test (`release` prepares the section and commit, no tag)
- [x] **DEV-REL-002**: write failing test (argument, version order, empty, `main`, dirty tree)
- [x] **DEV-REL-003**: write failing test (missing or wrong-date landing entry)
- [x] **DEV-REL-006**: write failing test (`publish` plan and notes for an untagged version)
- [x] **DEV-REL-007**: write failing test (`publish` is a no-op when the tag exists)
- [x] **DEV-REL-008**: write failing test (workflow permissions and SHA pins)
- [x] **DEV-REL-009**: write failing test (`backfill` creates the mapped tags once)
- [x] **DEV-REL-010**: write failing test (docs list the tasks; `AGENTS.md` lists `release`)
- [ ] `mise run sdd:red` accepted
- [ ] Implement; `mise run sdd:green` accepted
- [ ] Split `[Unreleased]` in `CHANGELOG.md` into the backfilled versions (open question 1)
- [ ] Update reference docs (`docs/reference/cli-and-tasks.md`), add `docs/how-to/cut-a-release.md`, update `AGENTS.md` and `CHANGELOG.md`
- [ ] `mise run sdd:verify`, then `mise run sdd:done`
- [ ] After merge: owner runs `mise run release:backfill`, checks the three Releases, then turns on immutable releases in repository settings
