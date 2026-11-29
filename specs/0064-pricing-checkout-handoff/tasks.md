# 0064 — Pricing checkout handoff: tasks

Run as one SDD cycle (or several, one per slice of IDs). `mise run sdd:done`
ticks the criterion lines automatically.

- [ ] `mise run sdd:start 0064 WEB-BILL-009 WEB-BILL-010 WEB-BILL-011 WEB-BILL-012 WEB-BILL-013 WEB-BILL-014`
- [ ] **WEB-BILL-009**: write failing test
- [ ] **WEB-BILL-010**: write failing test
- [ ] **WEB-BILL-011**: write failing test
- [ ] **WEB-BILL-012**: write failing test
- [ ] **WEB-BILL-013**: write failing test
- [ ] **WEB-BILL-014**: write failing test
- [ ] `mise run sdd:red` accepted
- [ ] Implement; `mise run sdd:green` accepted
- [ ] Update reference docs (`docs/reference/…`) and `CHANGELOG.md`
- [ ] `mise run sdd:verify`, then `mise run sdd:done`
