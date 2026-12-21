# Evidence index — final planning closure (20 Dec 2026)

Every conclusion in the closure documents maps to an artifact and a location. Paths are relative to `/home/claude/final-closure/` unless they are package paths, which are shown as `pkg:<file>` inside the final archive.

## Integrity anchors

| Artifact | SHA-256 | Result |
|---|---|---|
| `baseline/Electoral-System-M00-M02-v2.3.1.zip` (base) | `359fd86909bbe6e994a382da674d5b0f03fba2f5242f7b05fc1384d9e4e6fe74` | Matches the checksum delivered with v2.3.1. Inventory 75/75 OK (`baseline/inventory_check.txt`, 2026-12-20T17:35:01+07:00) |
| **`out/Electoral-System-M00-M02-v2.3.2.zip` (build rc4, FINAL)** | **`d894c06ac975f061ba3efd3462e4f920ed47917bd78b933c0e32220cd54e4e45`** | Inventory 77/77 OK (author 17:48 +07:00; Agent D independently) |
| `out/…superseded-rc3` | `c07a7dc938609da5f93260c9a0bfc2d2f6101472d0da2f2d65094551083126dc` | Superseded (Agent D addendum rc3: FAIL) |
| `out/…superseded-rc2` | `f9521291e20314441ff299bdccbb298f137556992ad9129fdaeaa9d837f672f7` | Superseded (Agent D main re-check: FAIL) |
| `out/…superseded-rc1` | `d8bae9486e5377db0b40fb6e50c8004f45816c49992c1bbee59a377dc92959d3` | Superseded during review |
| `out/…superseded-incomplete-layout` | `202c134795cb3ed679e32273e3288f237c370b0d320bbb4189ddbd8212af08ce` | Superseded (no `generator/`, `reviews/`) |
| `evidence/PM_instruction_2026-12-20_final_closure.txt` | `394d6d77ad3bf8d0bc738736afa614293f97703f303d63f75101d86b7725008b` | Copy of the current PM instruction; approvals in §6 (lines 215–222), no approval date stated |
| `evidence/PM_instruction_v2.3.1.txt` | `2eeea2e04ab822641e2b73d1303cad0333c3ddb186896aee727e81ef4288e470` | Previous instruction (B′ proposal, R2) |

Repository (read-only), checked at 2026-12-20T17:50:23+07:00:
- HEAD `9be84046a8b9d8281f5e0f018794a0eeaab150e7` (merge of PR #11). `git diff HEAD --quiet` exits 0.
- `refs/remotes/pr/10` = `6e9bcfa4eba40757d6523c044b045985a42e424e`, unchanged.
- 6 untracked entries, mtime 2026-12-18, pre-existing and not touched.

## Conclusions → evidence

| # | Conclusion | Evidence (artifact : location) | Label |
|---|---|---|---|
| 1 | Base package v2.3.1 intact | `baseline/inventory_check.txt`; `baseline/archive.sha256` | [Verified] |
| 2 | Final package is rc4 and intact | `out/…v2.3.2.zip.sha256`; `AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc4.md` §1 | [Verified] |
| 3 | Planning generator reproduces rc4 byte-for-byte | Agent D addendum rc4 (scratch rebuild, build 0 / validate 0) | [Verified — structural] |
| 4 | Agent D overall verdict on rc4: **PASS WITH CONDITIONS** (F-01 PASS WITH CONDITIONS — D6-01 MINOR; F-02, F-03, F-04, T-LBL-03 PASS) | `AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc4.md`; history in `AGENT_D_FINAL_DELTA_RECHECK.md` (rc2 FAIL) and the rc3 addendum (rc3 FAIL; retained outside the repository, see `PUBLICATION_CONTROL.md` §2) | [Verified — independent reviewer report] |
| 5 | T-LBL-03 split into T-LBL-03a (MSR) / T-LBL-03b (STRETCH) | `pkg:M01_MSR_test_specifications.md`; `pkg:M01_test_catalogue.md`; `pkg:M01_acceptance_criteria.md` A-AC-03; `pkg:M01_track_A_traceability_matrix.csv` rows A-001/7/8/13; `T_LBL_03_SCOPE_SEPARATION.md` | [Verified] |
| 6 | STRETCH tests cannot become MSR gates (structural guard) | `pkg:generator/validate.py` rule R6.9; mutation tests (author: 1; Agent D: 3) all exit 1 | [Verified — structural] |
| 7 | MSR 19.25 pd and A03 2.0 = 1.0 + 1.0 unchanged | `pkg:M02_capacity_calculation.md`; `pkg:M01_dependency_matrix.csv` `msr_effort_pd` sum; Agent D F-02 | [Verified] |
| 8 | PD-01 = B-Defer, PD-23 = B′, PD-30 = (b) APPROVED | `evidence/PM_instruction_2026-12-20_final_closure.txt` §6; recorded in `pkg:PM_DECISION_BRIEF.md`, `pkg:M01_open_decisions.md`, `pkg:00_EXECUTIVE_SUMMARY.md`, `pkg:M02_master_workplan.md` | [Verified] (date = instruction received; approval date not stated) |
| 9 | PD-02, PD-03, PD-04, PD-06, PD-07, PD-10, PD-11, PD-14, PD-31 OPEN; no WP authorised | `FINAL_OPEN_DECISION_REGISTER.md`; `pkg:M02_master_workplan.md` §5 ("not granted") | [Verified] |
| 10 | PD-05, PD-32, legal basis for opening: LEGAL CONFIRMATION REQUIRED | `FINAL_OPEN_DECISION_REGISTER.md`; `pkg:M01_commitment_opening_store.md` | [Legal confirmation needed] |
| 11 | Fabric deployment-level Q-04: NOT VERIFIABLE | `pkg:PM_DECISION_BRIEF.md` PD-30 analysis; `network/deploy.sh:12`; no tracked `configtx` | [Unverified for this repo] |
| 12 | A-009 has no accepted-risk record (A05 DEFERRED) | `pkg:M01_track_A_traceability_matrix.csv` row A-009 | [Verified] |
| 13 | G1 NOT APPROVED (PD-03 open) | `G1_G2_FINAL_REASSESSMENT.md` §G1 | Assessment, not a PM decision |
| 14 | G2 NOT APPROVED (11-item open set) | `G1_G2_FINAL_REASSESSMENT.md` §G2; same set in `pkg:00_EXECUTIVE_SUMMARY.md` and `pkg:M02_master_workplan.md` G2 row (Agent D D5-02 closed) | Assessment, not a PM decision |
| 15 | B′ figures: RC 7 / 18 / 28 Jan; buffer 0.93 d; offset 2 → 19 Jan (misses B′) | `pkg:M02_capacity_calculation.md` §3–§3a | [Assumption-based model] |
| 16 | All implementation tests NOT RUN; no implementation exists | `pkg:M01_test_catalogue.md` statuses | [Verified] |

## Closure documents (SHA-256 prefix at writing time)

These prefixes are the pre-correction values of 2026-12-20. Six documents were corrected afterwards by PR12-DOC-REMEDIATION-01; their current SHA-256 values are listed in `PUBLICATION_CONTROL.md` §4.

- `AGENT_D_FINAL_DELTA_RECHECK.md` b46e439d…
- `AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc3.md` 8f4aaaa6… — **retained outside the repository; not published** (`PUBLICATION_CONTROL.md` §2)
- `AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc4.md` 03cfddcd…
- `T_LBL_03_SCOPE_SEPARATION.md` c91c0740…
- `FINAL_OPEN_DECISION_REGISTER.md` 16eea5a9…
- `PM_DECISION_BRIEFS.md` d391563b…
- `G1_G2_FINAL_REASSESSMENT.md` c49088e5…
- `CHANGELOG.md` f0121bb4… (final value changes when this index is listed in it)
