# T-LBL-03 — MSR / STRETCH scope separation (Workstream B)

Package: Electoral-System M00–M02 **v2.3.2** (final planning closure), built from v2.3.1. Date: 2026-12-20 (Asia/Ho_Chi_Minh).
Instruction: PM "Final Planning Closure — Agent D Delta Review, T-LBL-03 Separation, and G1/G2 Reassessment" (copy: `evidence/PM_instruction_2026-12-20_final_closure.txt`).
Nature: planning documentation only. No repository file was edited (as of 2026-12-20, before PR #12 was published). No test was written or run. Both assertions are **NOT RUN** and **not implemented**.

## 1. Original ambiguity [Verified]

In v2.3.1, one test ID carried both assertions (`generator/v21_overlay.py:378`; rendered in `M01_MSR_test_specifications.md` and `M01_test_catalogue.md`):

> T-LBL-03 … Then: "label_resolved is False; … (A-AC-03b stretch; in MSR asserts PENDING_REVIEW only)"

Consequences:
- The ID sat in the MSR specification and in the A03 MSR test list. So a STRETCH assertion (`label_resolved == False`, A-AC-03b) could be read as an MSR release gate.
- Traceability row A-013 (closed by A-AC-03b) carried the MSR class "MSR (subset…); remainder STRETCH".
- The A03 task pack listed `src/legal_label.py` and `configs/config.yaml` among allowed paths without separating them from the MSR subset (Agent D v2.3.1 F-02).

## 2. Method and rationale

Method chosen: **split into two test IDs** (the PM instruction's first option). T-LBL-03 is retired as an ID.

| New ID | Class | AC | Assertion (Given registry `approved=True`, mapping absent / When label resolution) | Where defined | Gate |
|---|---|---|---|---|---|
| **T-LBL-03a** | MSR | A-AC-03a | `business_status == PENDING_REVIEW` for every record; no assertion on `label_resolved` | `M01_MSR_test_specifications.md` (14-field row), catalogue | MSR release gate — NOT RUN |
| **T-LBL-03b** | STRETCH | A-AC-03b | `label_resolved == False`; `approved=True` never appears with `LEGAL_UNRESOLVED` as a resolved label | `M01_test_catalogue.md` only (status "STRETCH — A-AC-03b; NOT an MSR release gate; NOT RUN; not implemented") | Not an MSR gate |

Rationale: separate IDs give separate pass/fail evidence and separate trace rows. A parent ID with two assertions would still let one ID appear in an MSR list. Neither assertion was removed, reworded to weaken it, or moved between classes.

## 3. MSR assertion — status
- T-LBL-03a, A-AC-03a: `business_status == PENDING_REVIEW`.
- In: A-AC-03 "Tests" line, A03 task-pack MSR test list, MSR test specification, traceability rows A-001, A-007, A-008.
- Status: **NOT RUN** (planning). Implementation status of A03: NOT STARTED.

## 4. STRETCH assertion — deferred status
- T-LBL-03b, A-AC-03b: `label_resolved == False`.
- In: catalogue (STRETCH status), separate A-AC-03 line "STRETCH tests (not an MSR release gate): T-LBL-03b", A03 task-pack note, traceability row A-013 (class "STRETCH (A-AC-03b; A03 remainder — not an MSR release gate)").
- Not in: MSR test specification, any MSR AC test list, any MSR-class trace row.
- Status: **STRETCH — deferred, NOT RUN, NOT IMPLEMENTED**. Nothing in this package claims A-AC-03b is implemented.

## 5. Updated traceability

| Finding | AC | WP | Class | Tests |
|---|---|---|---|---|
| A-001, A-007, A-008 | A-AC-03 (a) | A03 | MSR (subset: output and metric rules); remainder STRETCH | T-LBL-01, T-LBL-02, T-LBL-03a, T-LBL-04, T-LBL-08, T-LBL-09, T-LBL-10, T-LBL-11 |
| A-013 | A-AC-03 (b) | A03 | STRETCH (A-AC-03b; A03 remainder — not an MSR release gate) | T-LBL-03b |

A03 paths (task pack, proposed only):
- MSR: `modules/ballot-validation-ai/predict.py` (protected; requires PD-02 per-WP written authorisation — not granted), `src/evaluate.py`, new `tests/test_verdict_separation.py`.
- STRETCH only (excluded from MSR scope): `src/legal_label.py`, `configs/config.yaml` (empty `label_mapping` block only; protected).

Unchanged [Verified by rebuild: `build.py exit=0`, `validate.py exit=0`]: A03 estimate 2.0 pd = 1.0 MSR + 1.0 STRETCH; owner Member 1; MSR baseline 19.25 pd; all schedule figures (RC 7 / 18 / 28 Jan; B′ buffer 0.93 d).

## 6. Affected documents (v2.3.2)
`M01_MSR_test_specifications.md`, `M01_test_catalogue.md`, `M01_acceptance_criteria.md` (A-AC-03), `M02_task_packs.md` (A03), `M01_track_A_traceability_matrix.csv`, `CHANGELOG.md` §10.1, generator (`v232_overlay.py`, `build.py`, `validate.py`).

## 7. MSR gate independence from STRETCH
- [Verified — structural] New validator rule R6.9 fails the build if any STRETCH-catalogued test appears in the MSR specification, in an MSR AC test list, or on an MSR trace row, or if T-LBL-03a is missing from A-AC-03 / the MSR specification.
- [Verified — mutation test] Inserting T-LBL-03b into the A-AC-03 test list in a scratch copy made `validate.py` exit 1 with "R6.9 STRETCH test T-LBL-03b is in the MSR test list of A-AC-03".
- Limit: these are text and structure checks of planning documents. They do not prove anything about future code or test behaviour.

## 8. Remaining ambiguity
- Whether the release-notes checklist (T-DOC-01) should list A-AC-03b as a known STRETCH gap is not stated. [CẦN PM XÁC NHẬN] — low impact.
- The content of the technical→business mapping and any legal label remains `[Legal confirmation needed]`; T-LBL-03a/03b assert only the absence of an approved mapping.
- Agent D's final confirmation of this separation is recorded in `AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc4.md` (overall verdict **PASS WITH CONDITIONS**); the earlier rc2 report `AGENT_D_FINAL_DELTA_RECHECK.md` recorded FAIL (historical).

The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template.
