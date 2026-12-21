# G1 / G2 final reassessment (Workstream D)

Assessed: Sun 2026-12-20 17:35 +07:00, against package v2.3.2 and the PM instruction of 20 Dec 2026.

This is an evidence-based assessment by the planning team. **It is not a PM gate decision.** G1 and G2 are decided by the PM only. Neither verdict, nor any later PM approval of G1/G2, authorises implementation, commits, pushes, PRs or deployment.

Four levels are kept apart:

| Level | Meaning | Current state |
|---|---|---|
| Planning completeness | Every decision, dependency, AC and test is identified and consistent | Complete as far as structural checks show (`build.py`/`validate.py` exit 0). Agent D final verdict: **PASS WITH CONDITIONS** (`AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc4.md`); the earlier rc2 report `AGENT_D_FINAL_DELTA_RECHECK.md` recorded FAIL (historical) |
| Design approval (G1) | PM accepts the plan and the MSR boundaries | Not approved |
| Implementation authorisation (G2 + PD-02 + separate PM instruction) | PM authorises named WPs on named files | Not approved; no WP authorised |
| Deployment readiness | Release gates PASS with executed evidence | Not assessable. No implementation exists and all tests are NOT RUN. Q-04 is not claimed at deployment level |

## G1 — Planning readiness

Criteria are from `M02_master_workplan.md` §6.

| # | Dependency / criterion | Evidence | Status | Blocking effect | Closure action | Owner |
|---|---|---|---|---|---|---|
| 1 | All material PM decisions identified | `FINAL_OPEN_DECISION_REGISTER.md`; PM brief Tiers 1–3 | Met [Verified — document review] | none | — | — |
| 2a | PD-23 release scope | PM instruction 20 Dec 2026 | **APPROVED** (B′) | none | — | PM |
| 2b | PD-30 Q-04 boundary | PM instruction 20 Dec 2026 | **APPROVED** (b) | none | — | PM |
| 2c | PD-03 salt custody / Q-11 (MSR boundary: B07 in or out) | PM brief PD-03; `M01_salt_custody_options.md` | **OPEN** | Mandatory: MSR scope ambiguous until decided | PM selects A/B/C and records the Q-11 interpretation | PM |
| 3 | Every MSR WP has ACs | `M01_acceptance_criteria.md`; validator R6.x | Met [Verified — structural] | none | — | — |
| 4 | Critical dependencies identified | `M01_dependency_matrix.csv`; §3a needed-by table | Met [Verified — structural] | none | — | — |
| 5 | Security and privacy invariants preserved | No flag change, no ballot–voter linkage, no history rewrite; PD-30(b) recorded as a **planned** fail-closed remediation (B03-FC not implemented: `CommitBatch`, `AttestEmptySet` and `ProposeSupersedeExpectedSet` are enabled at `main` `9be8404`); T-LBL-03 split weakens nothing | Met for the planning documents (a statement about the documents, not about current code security). Agent D confirmation: see delta re-check | none | — | — |
| 6 | Agent D independent confirmation of F-01..F-04 | `AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc4.md` (final); `AGENT_D_FINAL_DELTA_RECHECK.md` (rc2, FAIL — historical) | **PASS WITH CONDITIONS** (rc4 addendum) | If FAIL: blocks G1 | Correct findings; re-check | Agent D / author |

**G1 verdict: NOT APPROVED.** Mandatory dependency PD-03 is unresolved. Under the rule "no unconditional approval while a mandatory dependency is unresolved", G1 cannot be APPROVED. APPROVED WITH CONDITIONS is also not appropriate, because PD-03 changes the MSR boundary itself (B07 in or out; under A/B, B′ is missed). It is a precondition, not a condition that can follow approval.

What turns G1 into a decision the PM can approve: a PD-03 decision recorded in writing (and, if Agent D reports a FAIL, those findings corrected and re-checked).

## G2 — Implementation authorisation readiness

| # | Dependency / criterion | Evidence | Status | Blocking effect | Closure action | Owner |
|---|---|---|---|---|---|---|
| 1 | MSR test definitions complete | `M01_MSR_test_specifications.md` (0 MSR pending; T-LBL-03a in, T-LBL-03b out) | Met [Verified — structural] | none | — | — |
| 2 | PD-02 per-WP written authorisation | `M02_master_workplan.md` §5: every row "not granted" | **OPEN** — no WP authorised | Mandatory: no MSR WP may touch a protected file | Written authorisation per WP (A01, A02, A03, B01, B03-FC, B04-FC, B05) | PM |
| 3 | PD-04 salt key source | PM brief | **OPEN** | Mandatory for A01 | Decide (a)/(b) and secret locations | PM |
| 4 | PD-06 commitment contents | PM brief | **OPEN** | Mandatory for A02, B01 | Decide | PM |
| 5 | PD-07 predict.py output; A-009 handling | PM brief; A-009 = A05 DEFERRED, no accepted-risk record | **OPEN** (direction (a) noted, not approved in writing) | Mandatory for A03 | Written decision + operator attestation + A-009 option | PM |
| 6 | PD-10 duplicate key | PM brief | **OPEN** | Mandatory for B01 | Decide | PM |
| 7 | PD-11 migration / set semantics | PM brief | **OPEN** | Mandatory for B01/B02 | Decide (fresh channel recommended) | PM |
| 8 | PD-14 hex case | PM brief | **OPEN** | Mandatory for B01/B05 | Decide (lowercase recommended); extend PD-02 if `merkle.go` | PM |
| 9 | PD-30(b) boundary | PM approval; A-AC-23 | **APPROVED** as a planning decision. **Not implemented:** at source level on `main` `9be8404`: `CommitBatch`, `AttestEmptySet` and `ProposeSupersedeExpectedSet` are enabled and no `DISABLED_PENDING` or equivalent guard exists; the boundary does not hold today | none for G2 as a planning gate; B03-FC needs PD-02 written authorisation. Deployment-level Q-04 NOT VERIFIABLE | Implement B03-FC only after PD-02 authorisation; until then describe B-026 as reachable at source level; do not claim Q-04 at deployment level | PM |
| 10 | PD-31 Q-06 | PM brief; needed by 8 Jan | **OPEN** | Mandatory for B04-FC; G2 on 21 Dec presupposes it by 8 Jan | Decide, or explicitly scope G2 to exclude B04-FC until decided | PM |
| 11 | Capacity / schedule approval | PD-23 = B′ approved; Member 1 reallocation still `[Assumption: PM confirms in PD-23]` | **PARTLY MET** — baseline approved, staffing assumption not explicitly confirmed | Conditional | PM confirms allocation, 0.7 FTE, start 22 Dec | PM |
| 12 | Ledger design note approval (before B01) | §3a: needed by 24 Dec (expected) | **OPEN** (note not yet written; Member 1 day 1) | Mandatory for B01 | Write note; PM approves | Member 1 / PM |
| 13 | PD-05 `[Legal confirmation needed]` | PM brief; needed by 30 Dec | **LEGAL CONFIRMATION REQUIRED** | Mandatory for A02 | Legal confirmation | PM + legal |
| 14 | Legal basis for opening commitments `[Legal confirmation needed]` | `M01_commitment_opening_store.md` | **LEGAL CONFIRMATION REQUIRED** | Any real opening is blocked; G2 effect on A02 [CẦN PM XÁC NHẬN] | Legal confirmation, or restrict to synthetic data | Legal + PM |
| 15 | Each WP has exact proposed paths; deferred workflows have **planned** controls | Task packs (A03 MSR/STRETCH paths split); B03-FC, B04-FC, A02-X (all planned, **not implemented**; at `main` `9be8404` the B03-FC workflows are enabled) | Met for the planning documents only [Verified — structural] | none | — | — |
| 16 | G1 | above | NOT APPROVED | G2 presupposes G1 | — | PM |

**G2 verdict: NOT APPROVED.** The G2 open set is the same as in the package (executive summary and workplan G2 row, build rc4): PD-02 per-WP written authorisation, PD-04, PD-05 `[Legal confirmation needed]`, PD-06, PD-07, PD-10, PD-11, PD-14, PD-31, the ledger design-note approval and PM confirmation of the B′ staffing assumptions. G1 is also outstanding. Item 14 (legal basis for opening commitments) is outside this set; its G2 effect is [CẦN PM XÁC NHẬN].

Even after every item above is closed and the PM approves G2, implementation still needs a separate, explicit PM instruction per WP. Committing, pushing, opening PRs, merging and deployment each need their own instruction.

## Schedule effect (B′)
- If all start-of-work decisions (G1, G2, PD-02, PD-03, PD-04, PD-06, PD-07, PD-10, PD-11, PD-14) are recorded by the end of Mon 21 Dec: expected RC 18 Jan 2027, PM acceptance 19 Jan, buffer 0.93 working days. These are planning estimates.
- Decisions on 22 Dec (offset 2): RC day 19.07 (19 Jan) — B′ missed.
- PD-03 = A or B: B07 ≥ 2.0 pd — B′ missed.
- PD-30 = (a) would have missed B′; (b) is approved, so this risk is closed.
