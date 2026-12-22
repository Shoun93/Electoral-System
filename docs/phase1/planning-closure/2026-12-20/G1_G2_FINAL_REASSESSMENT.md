# G1 / G2 final reassessment (Workstream D)

Assessed: Sun 2026-12-20 17:35 +07:00, against package v2.3.2 and the PM instruction of 20 Dec 2026.

This is an evidence-based assessment by the planning team. **The document itself is an assessment, not a PM gate decision, and it grants no authorisation.** The G1 approval recorded below is a formal PM gate decision, made by the PM in writing. This document does not grant G2 approval or implementation authorisation. G1 and G2 are decided by the PM only. Neither verdict, nor any later PM approval of G1/G2, authorises implementation, commits, pushes, PRs or deployment.

**Update 2026-12-22 (documentation only).** This update records later PM decisions (PM written instruction received 2026-12-21 19:13 +07:00; exact Q-12 definition and documentation scope confirmed in the PM instruction received 2026-12-22 00:53 +07:00):
- **G1 = APPROVED WITH CONDITIONS** under PD-03 Option C.
- **G2 = NOT APPROVED.**
- Conditional G2 option B: PD-05 is an A02 start gate and PD-31 a B04-FC start gate; neither is a G2 prerequisite.
- PD-02 stays OPEN, with the I01 exception (zero protected files).
- Q-11 compliance remains unresolved, and the 22 Dec start milestone is MISSED under the old B′ model (PM instruction received 2026-12-22 17:51 +07:00).

**Second update 2026-12-22 (documentation only).** PM decisions received 2026-12-22 19:31, 20:08 and 20:10 +07:00 (record: `PM_DECISION_RECORD_DESIGN_NOTE_B01_2026-12-22.md`, external archive):
- The ledger design note B01, revision 3, is approved as design baseline. PD-04, PD-06, PD-07, PD-10, PD-11 and PD-14 are decided.
- **G2 is still NOT APPROVED.** The design-note approval is not a G2 approval, a PD-02 authorisation or a start instruction.

**Notice, 2026-12-22:** PR #13 merged code labelled I01a, A01, A02 and an opening store to `main` (`844e22d`, 19:31 +07:00). It changes the protected files `main.py` and `src/secrets_store.py`. No G2 approval, PD-02 authorisation, PD-05 legal confirmation or start instruction for it is recorded in these documents. The merge is not an acceptance. Its disposition needs a PM decision [CẦN PM XÁC NHẬN].

The assessments of 20 Dec are kept and marked "was …". Criterion IDs G1-1…G1-5 and G2-1…G2-6 follow `M02_master_workplan.md` §6. **Phase 1 implementation is NOT AUTHORISED by this decision.**

Independent review is recommended assurance only. It is not a mandatory G1 criterion or blocker.

Five levels are kept apart: planning readiness (G1), G2 implementation-authorisation readiness, per-WP implementation authorisation, technical verification, and release readiness.

Four levels as assessed on 20 Dec (later changes are marked):

| Level | Meaning | Current state |
|---|---|---|
| Planning completeness | Every decision, dependency, AC and test is identified and consistent | Complete as far as structural checks show (`build.py`/`validate.py` exit 0). Agent D final verdict: **PASS WITH CONDITIONS** (`AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc4.md`); the earlier rc2 report `AGENT_D_FINAL_DELTA_RECHECK.md` recorded FAIL (historical) |
| Design approval (G1) | PM accepts the plan and the MSR boundaries | **APPROVED WITH CONDITIONS** (PD-03 Option C; 2026-12-21/22) — was "Not approved" (20 Dec) |
| Implementation authorisation (G2 + PD-02 + separate PM instruction) | PM authorises named WPs on named files | Not approved; no WP authorised (unchanged 2026-12-22) |
| Deployment readiness | Release gates PASS with executed evidence | Not assessable. As of 20 Dec: no implementation existed. Since `844e22d` (PR #13), `main` holds code labelled I01a, A01 and A02 and an opening store; none is accepted. Q-04 is not claimed at deployment level |

## G1 — Planning readiness

Criteria are from `M02_master_workplan.md` §6.

| # | Dependency / criterion | Evidence | Status | Blocking effect | Closure action | Owner |
|---|---|---|---|---|---|---|
| 1 (G1-1) | All material PM decisions identified | `FINAL_OPEN_DECISION_REGISTER.md`; PM brief Tiers 1–3 | Met [Verified — document review]; **formally approved by the PM as part of G1** (2026-12-21/22) | none | — | PM |
| 2a | PD-23 release scope | PM instruction 20 Dec 2026 | **APPROVED** (B′) | none | — | PM |
| 2b | PD-30 Q-04 boundary | PM instruction 20 Dec 2026 | **APPROVED** (b) | none | — | PM |
| 2c (G1-2) | PD-03 salt custody / Q-11 (MSR boundary: B07 in or out) | PM decision: PD-03 = **Option C** (PM written instruction received 2026-12-21 19:13 +07:00; exact Q-12 definition and documentation scope confirmed in the PM instruction received 2026-12-22 00:53 +07:00) | **RESOLVED WITH CONDITIONS** — was OPEN (20 Dec). Salt stays hex in PDC (`main.go:283`); L-001 unresolved residual risk; selecting Option C does not prove Q-11 compliance, which remains unresolved (PM instruction received 2026-12-22 17:51 +07:00) [CẦN PM XÁC NHẬN]; image filenames out of CSV: NOT IMPLEMENTED; fail-closed `BALLOT_SALT_KEY` and removal of the unsafe local fallback-key mechanism: Required before A01 acceptance — code merged to `main` in PR #13 (`844e22d`, 2026-12-22); NOT ACCEPTED. No PD-02 authorisation is recorded. Research and synthetic data only in Phase 1. No real election images or data before legal confirmation under Q-12 (`[LEGAL CONFIRMATION REQUIRED] — Cấm sử dụng ảnh/dữ liệu bầu cử thật trước khi có kết luận pháp lý; toàn bộ kiểm thử hiện tại chỉ chạy trên dữ liệu giả lập.`) and the salt-custody upgrade to an external secret manager/KMS or custody separation | none for G1 | Conditions carried into A01/A02 and into any real-data decision. Historical closure action (20 Dec): "PM selects A/B/C and records the Q-11 interpretation"; no verified record of a Q-11 interpretation exists | PM |
| 3 (G1-3) | Every MSR WP has ACs | `M01_acceptance_criteria.md`; validator R6.x | Met [Verified — structural] | none | — | — |
| 4 (G1-4) | Critical dependencies identified | `M01_dependency_matrix.csv`; §3a needed-by table | Met [Verified — structural] | none | — | — |
| 5 (G1-5) | Security and privacy invariants preserved | No flag change, no ballot–voter linkage, no history rewrite; PD-30(b) recorded as a **planned** fail-closed remediation (B03-FC not implemented: `CommitBatch`, `AttestEmptySet` and `ProposeSupersedeExpectedSet` are enabled on `main`, read at `9be8404`; chaincode unchanged at `844e22d`); T-LBL-03 split weakens nothing | **Accepted at planning level only** (PM, G1) — was "Met for the planning documents" (20 Dec). L-001 is retained as an unresolved residual risk. Code security is **not** verified; B-002 and B-026 remain open. Agent D confirmation: see delta re-check | none | — | PM |
| 6 (assurance) | Agent D independent confirmation of F-01..F-04 | `AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc4.md` (final); `AGENT_D_FINAL_DELTA_RECHECK.md` (rc2, FAIL — historical) | **PASS WITH CONDITIONS** (rc4 addendum) | None for G1: independent review is recommended assurance only, not a mandatory G1 criterion or blocker (PM, 2026-12-21/22) — was treated as a G1 blocker on FAIL (20 Dec, superseded) | Correct findings; re-check | Agent D / author |

**G1 status (PM decision, PM written instruction received 2026-12-21 19:13 +07:00; exact Q-12 definition and documentation scope confirmed in the PM instruction received 2026-12-22 00:53 +07:00): APPROVED WITH CONDITIONS** under PD-03 Option C. G1-2 is RESOLVED WITH CONDITIONS. This is planning readiness only. It is not a technical security certification, a G2 approval, implementation authorisation or release approval. Row 6 and any other independent review are recommended assurance, not mandatory G1 criteria.

*Historical verdict (20 Dec 2026, superseded by the PM decision above):* **G1 verdict: NOT APPROVED.** Mandatory dependency PD-03 is unresolved. Under the rule "no unconditional approval while a mandatory dependency is unresolved", G1 cannot be APPROVED. APPROVED WITH CONDITIONS is also not appropriate, because PD-03 changes the MSR boundary itself (B07 in or out; under A/B, B′ is missed). It is a precondition, not a condition that can follow approval.

*Historical analysis (20 Dec 2026, superseded by the PM decision above; not a current G1 criterion or condition):* What turns G1 into a decision the PM can approve: a PD-03 decision recorded in writing (and, if Agent D reports a FAIL, those findings corrected and re-checked).

## G2 — Implementation authorisation readiness

| # | Dependency / criterion | Evidence | Status | Blocking effect | Closure action | Owner |
|---|---|---|---|---|---|---|
| 1 (G2-1) | MSR test definitions complete | `M01_MSR_test_specifications.md` (0 MSR pending; T-LBL-03a in, T-LBL-03b out) | **NEEDS PM CONFIRMATION** — was Met (20 Dec). Decisions of 2026-12-22 added or changed MSR tests: T-FC-08, T-MOD-01 to 03, T-IMG-02, T-DUP-05, T-MRK-01 and tests for DN-AC-1 to 4. Draft definitions exist (`MSR_TEST_SPEC_ADDENDUM_2026-12-22.md`, revision 2 after independent review, external archive), NOT APPROVED, NOT RUN | Mandatory | Approve or correct the draft definitions | PM |
| 2 (G2-6) | PD-02 per-WP written authorisation | `M02_master_workplan.md` §5: every mapped row "not granted" (rows with no mapped WP show "—") | **OPEN** — no WP authorised. I01 exception (PM Option B, 2026-12-21/22): zero protected files, no separate protected-file authorisation needed; this is not implementation authorisation | Mandatory: no MSR WP may touch a protected file | Written authorisation per WP (A01 incl. two lines of `config.yaml`, A02, A03, B01, B03-FC, B04-FC, B05). `merkle/merkle.go` is not needed (PD-14) | PM |
| 3 (G2-5) | PD-04 salt key source | PM decision record | **DECIDED — (a)** (PM 2026-12-22) — was OPEN (20 Dec) | none for G2 | A01 proposes the new path values in its implementation plan | Member 2 |
| 4 (G2-5) | PD-06 commitment contents | PM decision record | **DECIDED — (a)** (PM 2026-12-22) — was OPEN (20 Dec) | none for G2 | — | — |
| 5 (G2-5) | PD-07 predict.py output; A-009 handling | PM decision record | **DECIDED — (a)** (PM 2026-12-22) — was OPEN (20 Dec). A-009 = option (ii), fix inside A03, +0.5 person-day. **OPEN: operator attestation on old run directories** | Mandatory for G2 (G2-5) and for A03 | Written operator attestation. If an old run directory exists, A-001 is P0 and option (b) applies until A03 merges | PM + operator |
| 6 (G2-5) | PD-10 duplicate key | PM decision record | **DECIDED — (a)**, synthetic data only (PM 2026-12-22) — was OPEN (20 Dec) | none for G2 | — | — |
| 7 (G2-5) | PD-11 migration / set semantics | PM decision record | **DECIDED — (a)** (PM 2026-12-22) — was OPEN (20 Dec). Refs not carried over on supersede are released, in B03 | none for G2 | — | — |
| 8 (G2-5) | PD-14 hex case | PM decision record | **DECIDED — (a)**, in `requireHex`; `merkle.go` unchanged (PM 2026-12-22) — was OPEN (20 Dec) | none for G2 | — | — |
| 9 (G2-4) | PD-30(b) boundary | PM approval; A-AC-23 | **APPROVED** as a planning decision. **Not implemented:** at source level on `main` (read at `9be8404`; chaincode unchanged at `844e22d`): `CommitBatch`, `AttestEmptySet` and `ProposeSupersedeExpectedSet` are enabled and no `DISABLED_PENDING` or equivalent guard exists; the boundary does not hold today | none for G2 as a planning gate; B03-FC needs PD-02 written authorisation. Deployment-level Q-04 NOT VERIFIABLE | Implement B03-FC only after PD-02 authorisation; until then describe B-026 as reachable at source level; do not claim Q-04 at deployment level | PM |
| 10 (start gate) | PD-31 Q-06 | PM brief; needed by 8 Jan (old B′ model, historical) | **OPEN** | **Not a G2 prerequisite** (Conditional G2 option B, 2026-12-21/22). **B04-FC must not start** without a written PD-31 decision. Was "Mandatory for B04-FC; G2 on 21 Dec presupposes it by 8 Jan" | Written PD-31 decision before B04-FC starts | PM |
| 11 (G2-6) | Capacity / schedule approval | PD-23 = B′ approved; Member 1 reallocation still `[Assumption: PM confirms in PD-23]` | **PARTLY MET** — baseline approved, staffing assumption not explicitly confirmed. Effort basis since 2026-12-22: MSR 19.75 pd, Member 1 7.00 pd; the A02 additions are estimated at +0.5 pd `[Assumption]`, which gives 20.25 pd if I01a, A01 and A02 are done in full | Conditional. The 22 Dec start milestone is **MISSED** under the old B′ model (PM instruction received 2026-12-22 17:51 +07:00) | PM confirms allocation and FTE, and decides on a new schedule. Historical closure action (20 Dec): "PM confirms allocation, 0.7 FTE, start 22 Dec" | PM |
| 12 (G2-5) | Ledger design note approval (**before the G2 request**; was "before B01") | §3a: needed by 24 Dec (expected; old B′ model, historical); PM instruction received 2026-12-22 18:52 +07:00 | **APPROVED** (PM 2026-12-22 19:31 +07:00): `LEDGER_DESIGN_NOTE_B01_DRAFT_2026-12-22.md`, revision 3 (external archive) — was OPEN. Historical timing (20 Dec): "Member 1 day 1" | Closed for G2. B01 and B03-FC must reach any channel together | — | — |
| 13 (start gate) | PD-05 `[Legal confirmation needed]` | PM brief; needed by 30 Dec (old B′ model, historical) | **LEGAL CONFIRMATION REQUIRED** | **Not a G2 prerequisite** (Conditional G2 option B, 2026-12-21/22). **A02 must not start** without PD-05 legal confirmation. Was "Mandatory for A02" | Legal confirmation before A02 starts | PM + legal |
| 14 (open question) | Legal basis for opening commitments `[Legal confirmation needed]` | `M01_commitment_opening_store.md` | **LEGAL CONFIRMATION REQUIRED** | Any real opening is blocked; G2 effect on A02 [CẦN PM XÁC NHẬN]. An implementation was merged in PR #13 (`844e22d`) before this question was answered | Legal confirmation, or restrict to synthetic data | Legal + PM |
| 15 (G2-3, G2-4) | Each WP has exact proposed paths; deferred workflows have **planned** controls | Task packs (A03 MSR/STRETCH paths split); B03-FC, B04-FC, A02-X (all planned, **not implemented**; on `main` (read at `9be8404`; chaincode unchanged at `844e22d`) the B03-FC workflows are enabled) | Met for the planning documents only [Verified — structural] | none | — | — |
| 16 (G2-pre) | G1 | above | **APPROVED WITH CONDITIONS** (2026-12-21/22) — was NOT APPROVED (20 Dec) | Satisfied as a prerequisite; G1's conditions carry into A01/A02 | — | PM |

**G2 status (unchanged by the PM decision of 2026-12-21/22): NOT APPROVED.** G2-5 and G2-6 remain **OPEN**.
- G2-2 (protected-file mapping ready for PM authorisation) has no row above. `M02_master_workplan.md` §6 records it as "(2) yes (§5)". That is the package's own readiness statement, not a PM authorisation. The missing authorisation is tracked under G2-6 (row 2).
- G2-5 is open on: the operator attestation on old run directories (PD-07). PD-04, PD-06, PD-07, PD-10, PD-11, PD-14 and the ledger design note are decided (2026-12-22).
- G2-1 needs PM confirmation, because MSR tests were added or changed (row 1).
- G2-6 is open on: capacity and schedule (staffing assumptions not confirmed; no PM-approved schedule replaces the missed B′ start), and PD-02.
- PD-05 and PD-31 are no longer G2 prerequisites (Conditional G2 option B). They gate the start of A02 and B04-FC respectively.
- G2 approval needs complete G2-5 and G2-6 evidence, a confirmed G2-1, and a separate PM G2 decision. When issued, it will not authorise MSR WPs as a group; each WP still needs separate written authorisation.

*Historical verdict (20 Dec 2026, partly superseded: PD-05 and PD-31 are no longer in the G2 set, and G1 is approved):* **G2 verdict: NOT APPROVED.** The G2 open set is the same as in the package (executive summary and workplan G2 row, build rc4): PD-02 per-WP written authorisation, PD-04, PD-05 `[Legal confirmation needed]`, PD-06, PD-07, PD-10, PD-11, PD-14, PD-31, the ledger design-note approval and PM confirmation of the B′ staffing assumptions. G1 is also outstanding. Item 14 (legal basis for opening commitments) is outside this set; its G2 effect is [CẦN PM XÁC NHẬN].

Even after every item above is closed and the PM approves G2, implementation still needs a separate, explicit PM instruction per WP. Committing, pushing, opening PRs, merging and deployment each need their own instruction.

## Schedule effect (B′)
**The 22 Dec start milestone is MISSED under the old B′ model** (PM instruction received 2026-12-22 17:51 +07:00). By that model, B′ (RC by 18 Jan, PM acceptance 19 Jan) can no longer be met. The PM has approved no revised schedule. A replacement has been prepared for PM review only: **PROPOSAL — NOT APPROVED BY PM** (external archive, `B_PRIME_SCHEDULE_PROPOSAL_2026-12-22.md`).

*Historical planning model of 20 Dec 2026, kept unchanged:*

- If all start-of-work decisions (G1, G2, PD-02, PD-03, PD-04, PD-06, PD-07, PD-10, PD-11, PD-14) are recorded by the end of Mon 21 Dec: expected RC 18 Jan 2027, PM acceptance 19 Jan, buffer 0.93 working days. These are planning estimates.
- Decisions on 22 Dec (offset 2): RC day 19.07 (19 Jan) — B′ missed.
- PD-03 = A or B: B07 ≥ 2.0 pd — B′ missed.
- PD-30 = (a) would have missed B′; (b) is approved, so this risk is closed.
