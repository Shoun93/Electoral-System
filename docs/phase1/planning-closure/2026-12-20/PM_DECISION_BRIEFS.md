# PM decision briefs — open items (Workstream C)

Recorded Sun 2026-12-20 17:35 +07:00. B′ needs the start-of-work decisions **by the end of Mon 21 Dec 2026** (not yet passed). Full records: `FINAL_OPEN_DECISION_REGISTER.md`.

Each "Recommendation" below is the planning team's proposal. **None is an approval.** A decision counts only when the PM (or legal owner) records it in writing.

Already approved (PM instruction received 20 Dec 2026): **PD-01 = B-Defer**, **PD-23 = B′ planning baseline**, **PD-30 = option (b) fail-closed default** (planning decision; the B03-FC remediation is not implemented, and the affected workflows are enabled at `main` `9be8404`). No further action is needed on these, except the staffing confirmation in brief 10.

| # | ID | What the PM must decide | Options | Recommendation (not approved) | Effect if not decided by end of 21 Dec |
|---|---|---|---|---|---|
| 1 | PD-02 | Written per-WP authorisation for protected files | (a) per-WP for MSR WPs; (b) none; (c) other mapping | (a), one written authorisation per WP: A01, A02, A03 (MSR: `predict.py` only), B01, B03-FC, B04-FC, B05. Add `merkle/merkle.go` to B05 only if PD-14 = (a) inside Merkle | No MSR WP can start; RC slips day for day |
| 2 | PD-03 | Salt custody / Q-11 interpretation | A / B / C | PM interpretation needed. A/B miss B′ (B07 ≥ 2.0 pd). C requires the PM ruling that PDC is "off-ledger", with B-014 recorded as a privacy risk | G1 cannot be assessed as approved |
| 3 | PD-04 | Salt key source; locations of key records, ciphertext, derived data | (a) env var now, KMS Phase 2; (b) KMS/HSM now | (a), with all secret paths outside the git work tree | A01 cannot start |
| 4 | PD-06 | `image_sha256` in commitment; filename↔pseudo_id map | (a) keep in PDC; (b) drop | (a); no filename↔pseudo_id map | A02/B01 scope ambiguous |
| 5 | PD-07 | `predict.py` output until a mapping is approved; A-009 handling | (a) technical-only; (b) disable CLI. A-009: (i) A05 stretch, (ii) fix in A03, (iii) accepted risk | (a) as already selected as design direction. Record in writing: the operator attestation (no old run directory) and one A-009 option | A03 cannot start. A-009 has no recorded accepted risk or remediation |
| 6 | PD-10 | Duplicate identity key | (a) declared image index; (b) none | PM choice; (a) needs a supersede correction path | B01 design note incomplete |
| 7 | PD-11 | Ledger migration; `refowner` rule | (a) fresh channel; (b) migration script | (a) fresh test channel | B01/B02 cannot start |
| 8 | PD-14 | Hex case rule | (a) lowercase only; (b) normalise | (a) lowercase (strict); note the Go behaviour change and the `merkle.go` impact | B01/B05 cannot start |
| 9 | G1 / G2 | Gate decisions | approve / approve with conditions / not approve | See `G1_G2_FINAL_REASSESSMENT.md`: both currently assessed NOT APPROVED | Work cannot start |
| 10 | PD-23 follow-up | Confirm the staffing assumptions in the B′ baseline | confirm / change | Confirm in writing: Member 1 reallocation, 0.7 FTE per member, start 22 Dec | G2 item 6 stays conditional |

Later needed-by dates (expected scenario):

| ID | Owner | Needed by | Action |
|---|---|---|---|
| PD-05 `[Legal confirmation needed]` | PM + legal | 30 Dec (A02 start) | Legal confirmation on identity fields in synthetic images. Options: (a) synthetic-only limit; (b) mask the identity region; (c) template change — breaks the preservation rule |
| PD-31 | PM | 8 Jan (B04-FC start) | Q-06 option. Giving G2 on 21 Dec presupposes this date [CẦN PM XÁC NHẬN] |
| PD-32 `[Legal confirmation needed]` | PM + legal | 14 Jan (I03 start) | Retention periods, small-cell threshold, AUDIT_RESTRICTED readers |
| LB-OPEN `[Legal confirmation needed]` | legal + PM | before any real opening | Legal basis and reason codes for opening a commitment; state whether A02 may build the mechanism before it [CẦN PM XÁC NHẬN] |
| FAB-Q04 | PM + network owner | before any deployment-readiness claim | Record as a Phase 2 item or accepted limit. Q-04 is not claimed at deployment level |

Boundary: approving any item above does not authorise implementation, commits, pushes, PRs or deployment. Each of those needs its own explicit PM instruction.
