# Agent D — Addendum: confirmation re-check of build rc4 (D5-01, D5-02, D4-04, D4-07)

Reviewer: Agent D (independent QA; not an author). This addendum supplements `AGENT_D_FINAL_DELTA_RECHECK.md` (rc2) and `AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc3.md`; both are unchanged.
This addendum does not authorise implementation, G1 or G2.

## 1. Identity, integrity, method

| Item | Result |
|---|---|
| Timestamps (`date -Iseconds`) | start 2026-12-20T17:48:54+07:00; end 2026-12-20T17:49:29+07:00 |
| Archive under review (rc4) | `/home/claude/final-closure/out/Electoral-System-M00-M02-v2.3.2.zip`, SHA-256 **`d894c06ac975f061ba3efd3462e4f920ed47917bd78b933c0e32220cd54e4e45`** |
| Checksum | [Verified] computed value equals the `.sha256` file; `sha256sum -c` → OK; unchanged at the end |
| Inventory | [Verified] `sha256sum -c FILE_INVENTORY.sha256` exit 0; 77/77 OK; 0 failures; 78 files extracted (77 + the inventory itself). Extraction: `/tmp/agentD.rc4.u4oK/` |
| Superseded rc3 | `…zip.superseded-rc3`, SHA-256 `c07a7dc938609da5f93260c9a0bfc2d2f6101472d0da2f2d65094551083126dc` [Verified] |
| Repository | [Verified] HEAD `9be84046a8b9d8281f5e0f018794a0eeaab150e7`; `git diff HEAD --quiet` exit 0 at the start and at the end |
| Scratch rebuild | `/tmp/agentD.gen4.7pyP/` (same layout as before: symlink to the repo, `reviews/` beside the scripts; no code edited). Result:<br>• `sh rebuild.sh` → **`build.py exit=0 validate.py exit=0`, `rebuild.sh exit=0`**<br>• PROBLEMS none; validate errors none<br>• catalogue 245 / 226 / 19; MSR pending 0; `STRETCH 1`; R6.9 note `['T-LBL-03b']`<br>• every regenerated `pkg/` file is byte-identical to rc4; `CONSISTENCY_REPORT.txt` is identical after sort; `workplan_generated.md` is identical |
| rc3 → rc4 changed files | 00_EXECUTIVE_SUMMARY.md, CHANGELOG.md, CONSISTENCY_REPORT.txt (R6.8 notes only), FILE_INVENTORY.sha256, M01_open_decisions.md, M02_master_workplan.md, PACKAGE_VERSION.txt, PM_DECISION_BRIEF.md. `generator/` is unchanged (`diff -rq` empty). Catalogue, MSR spec, acceptance criteria, task packs, traceability and dependency matrices are byte-identical to rc3 |

### 1.1 No figure, estimate, owner, control, label or test status changed (rc3 → rc4)

[Verified] In each changed md file, the figures matching `N.NN pd|d`, `NN Jan` and `day NN.NN` are identical in removed and added lines.

Token counts over root md/csv, rc3 → rc4:

| Token | rc3 → rc4 |
|---|---|
| `NOT RUN` | 335 → 335 |
| `Unverified for this repo` | 22 → 22 |
| `CẦN PM XÁC NHẬN` | 34 → 34 |
| `NOT_IMPLEMENTED` | 45 → 45 |
| `not claimed at deployment level` | 11 → 11 |
| `DISABLED_PENDING_B03_Q04` | 12 → 12 |
| `authorisation NOT granted` | 32 → 32 |
| template disclaimer | 11 → 11 |
| `PASS` | 172 → 172 |
| `HOLD` | 8 → 8 |
| `NOT STARTED` | 124 → 124 |
| `[Assumption` | 65 → 65 |
| `Legal confirmation needed` | 40 → **44** |
| `NOT APPROVED` | 11 → **12** |
| `APPROVED` | 43 → **44** |

The increases are additions, not weakening:
- `Legal confirmation needed` +4: PD-05 `[Legal confirmation needed]` added to the G2 open set in exec `:65`, workplan `:99` (twice) and CHANGELOG §10.3b.
- `NOT APPROVED` / `APPROVED` +1 each: CHANGELOG §10.3b text.

No new approval was introduced. The only new approval wording is brief `:3` "PD-23 itself is approved as the planning baseline; that approval does not approve G1, G2 or any implementation", which is consistent with PM instruction §6.

The CHANGELOG §10.3b claim "No figure, estimate, owner, control, label or test status changed" is **confirmed** at the static level.

## 2. Item status

| ID | Status | Evidence |
|---|---|---|
| D5-01 (MAJOR) | **CLOSED** | [Verified] grep `formal PD-23` → 0 hits outside CHANGELOG; no `PD-23 … NOT APPROVED` statement remains. `PM_DECISION_BRIEF.md:3` now reads: "G1 and G2 remain with the PM and are NOT APPROVED (PD-23 itself is approved as the planning baseline; that approval does not approve G1, G2 or any implementation); implementation HOLD" |
| D5-02 (MINOR) | **CLOSED** | [Verified] The same 11-item G2 open set appears in all three places:<br>• exec `:65`<br>• workplan `:99` (item (5): PD-04, PD-05 `[Legal]`, PD-06, PD-07, PD-10, PD-11, PD-14, PD-31, design note; item (6): staffing confirmation, PD-02; plus the explicit "G2 open set (same in the executive summary and `G1_G2_FINAL_REASSESSMENT.md`)" list)<br>• `G1_G2_FINAL_REASSESSMENT.md:56`<br>The set is: PD-02 per-WP written authorisation, PD-04, PD-05 `[Legal confirmation needed]`, PD-06, PD-07, PD-10, PD-11, PD-14, PD-31, ledger design-note approval, PM confirmation of the B′ staffing assumptions. See §3 for the reassessment table check. A new MINOR issue arises from this fix: D6-01 |
| D4-04 (MINOR) | **CLOSED** | [Verified] grep `on 20 Dec 2026` over root md/csv (excluding CHANGELOG) → 0 hits. Brief `:7`, exec `:54` and register `:5` now read "by the PM (instruction received 20 Dec 2026)" |
| D4-07 (MINOR) | **CLOSED** | [Verified] `PACKAGE_VERSION.txt`: "v2.3.2 (final planning closure), build rc4 — final"; "superseded builds of v2.3.2: rc3 (c07a7dc9…26dc), rc2 (f9521291…72f7), rc1 (d8bae948…59d3), incomplete-layout build (202c1347…08ce)". All four prefixes/suffixes match the archives in `out/`. The final SHA-256 is to be recorded in `EVIDENCE_INDEX.md` / `FINAL_PM_HANDOFF.md`. Per the coordinator, both are written after this verdict, so they are not assessed here |
| D4-01, D4-02, D4-03, D4-05, D4-06 | remain **CLOSED** | Their files were unchanged rc3 → rc4, except the lines above |
| D4-08 | INFO, open | "presupposes PD-31 by that date" wording unchanged (brief `:7`, exec `:54`, register `:5`) |

## 3. `G1_G2_FINAL_REASSESSMENT.md` against the package G2 set

File mtime: 2026-12-20 17:48:38 +0700.

- [Verified] G2 table rows map one-to-one to the package set:
  - 2 PD-02, 3 PD-04, 4 PD-06, 5 PD-07, 6 PD-10, 7 PD-11, 8 PD-14;
  - 10 PD-31, 11 staffing/capacity confirmation, 12 ledger design-note approval, 13 PD-05.
- Row 9 (PD-30(b)) is APPROVED, with the boundary kept. That matches the package's "PD-30 = (b) approved; its boundary applies".
- Rows 14 (legal basis for opening) and 16 (G1) are explicitly marked as outside the set. Row 14's G2 effect is [CẦN PM XÁC NHẬN]. Row 16 says "G2 presupposes G1". This adds no contradiction.
- `:56` states the same set verbatim as the package. G2 verdict NOT APPROVED.
- `:58` states that G2 approval does not authorise implementation.
- **Result: consistent with the package.** No invented approval and no wrong status found.

## 4. New finding

| ID | Severity | Description | Location | Recommended fix |
|---|---|---|---|---|
| D6-01 | MINOR | G2 is in the list of decisions due by the end of 21 Dec. Its open set now includes three items with later needed-by dates in §3a: PD-05 `[Legal]` (30 Dec), the ledger design-note approval (24 Dec) and PD-31 (8 Jan). The presupposition sentence names only PD-31 ("giving G1/G2 on 21 Dec presupposes PD-31 by that date"). A reader could conclude that G2 on 21 Dec needs PD-05 legal confirmation by 21 Dec, or that B′ is unreachable. This is a completeness gap, not an approval or status error; it was introduced by the D5-02 fix | brief `:7`; exec `:54`; register `:5`; capacity `:59`; reassessment row 10 | Extend the sentence: "giving G1/G2 on 21 Dec presupposes PD-05 `[Legal]`, the ledger design-note approval and PD-31 by their own needed-by dates (§3a)". Text only; no figure changes |

## 5. Final verdicts (rc4)

| Finding | Verdict | Basis |
|---|---|---|
| F-01 | **PASS WITH CONDITIONS** | D4-01, D5-01, D5-02 and D4-04 are closed. The list is identical where carried. Only PD-01/PD-23/PD-30 are approved, matching PM instruction §6. No approved decision is presented as open, and the G1/G2 sets are consistent across the exec summary, workplan and reassessment. Condition: D6-01 (MINOR) |
| F-02 | **PASS** | A03 2.0 = 1.0 MSR + 1.0 STRETCH; MSR 19.25 pd; scope and PD-02 wording unchanged since rc2; figures unchanged |
| F-03 | **PASS** | T-XA-16 and A-AC-07 unchanged since rc2. No control, label or status weakened (§1.1) |
| F-04 | **PASS** | D4-06 and D4-07 closed; rc4 identifies itself and all superseded builds; no dangling test IDs (rebuild + validator) |
| T-LBL-03 separation | **PASS** | Spec, catalogue, AC, trace and task-pack DoD unchanged since rc3; R6.9 holds in the rebuild |

**Overall verdict (rc4): PASS WITH CONDITIONS.**

The sole condition is D6-01 (MINOR, text-only). It does not block PM review of the package. If it is fixed, a grep check is enough. D4-08 remains INFO.

## 6. Limitations

- These are static text and structure checks plus one generator rebuild. They are not semantic proof and not implementation evidence. Every implementation test remains NOT RUN.
- Only the rc3 → rc4 delta and the items named above were re-examined. Earlier conclusions rest on the main report and the rc3 addendum. The main report itself missed D5-01 in rc2.
- `EVIDENCE_INDEX.md`, `FINAL_PM_HANDOFF.md`, `T_LBL_03_SCOPE_SEPARATION.md`, `PM_DECISION_BRIEFS.md` and the external `CHANGELOG.md` were not reviewed.

This addendum is planning validation only. It does not authorise implementation, G1, or G2.
