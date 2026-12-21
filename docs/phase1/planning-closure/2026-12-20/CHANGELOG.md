# CHANGELOG — final planning closure (20 Dec 2026)

Scope: work done under the PM instruction "Final Planning Closure — Agent D Delta Review, T-LBL-03 Separation, and G1/G2 Reassessment" (Sun 2026-12-20 17:34 +07:00). Planning and documentation only. No repository file, branch, PR or CI workflow was touched by this work (as of 2026-12-20, before PR #12 was published; the later publication and corrections are recorded in `PUBLICATION_CONTROL.md`).

## Baseline (§3)
- v2.3.1 archive verified:
  - SHA-256 `359fd86909bbe6e994a382da674d5b0f03fba2f5242f7b05fc1384d9e4e6fe74`. It matches the checksum delivered to the PM with v2.3.1. The instruction itself carries no checksum value.
  - `FILE_INVENTORY.sha256`: 75/75 OK. `unzip -tq`: no errors. Time 2026-12-20T17:35:01+07:00.
- Repository: HEAD `9be84046a8b9d8281f5e0f018794a0eeaab150e7` (merge of PR #11). Tracked files clean. `refs/remotes/pr/10` = `6e9bcfa4…` (unchanged).
- Untracked files: `.env.example`, `.github/workflows/demo-tests.yml`, `demo/`, `docs/interim/`, `scripts/`, `tools/` — mtimes 2026-12-18. They pre-date this assignment and were not touched.

## Package v2.3.1 → v2.3.2 (details: package `CHANGELOG.md` §10)
1. T-LBL-03 split into T-LBL-03a (MSR, A-AC-03a) and T-LBL-03b (STRETCH, A-AC-03b). The A-013 trace row became STRETCH. A03 MSR and STRETCH paths were separated. New validator rule R6.9; mutation-tested.
2. PM approvals recorded:
   - PD-01 = B-Defer;
   - PD-23 = B′;
   - PD-30 = (b).

   They appear in the PM brief, executive summary, decision register, §3a note, workplan (baseline line, PD-23 heading, §4 heading, G1/G2 rows) and A-AC-23 wording.
3. Version headers v2.3.2; `PACKAGE_VERSION.txt`; generator includes `v232_overlay.py`.
4. Unchanged: estimates (MSR 19.25 pd; A03 2.0 = 1.0 + 1.0), owners, schedule, every control, every `[Legal confirmation needed]` label, every NOT RUN status.

## Archive history (nothing overwritten)

| File in `out/` | SHA-256 | Status |
|---|---|---|
| `…v2.3.2.zip.superseded-incomplete-layout` | `202c1347…08ce` | First build: package root only (46 inventory entries), without `generator/` and `reviews/`. Superseded |
| `…v2.3.2.zip.superseded-rc1` | `d8bae948…59d3` | Full layout (77). Superseded after the author found remaining PD-23/PD-30 wording in the workplan and A-AC-23. Agent D was notified during review |
| `…v2.3.2.zip.superseded-rc2` | `f9521291e20314441ff299bdccbb298f137556992ad9129fdaeaa9d837f672f7` | Reviewed by Agent D: **FAIL** (D4-01 MAJOR: exec G1/G2 lines still showed PD-23/PD-30 open; MINOR D4-02…D4-07). Superseded |
| `…v2.3.2.zip.superseded-rc3` | `c07a7dc938609da5f93260c9a0bfc2d2f6101472d0da2f2d65094551083126dc` | Agent D addendum rc3: **FAIL** (new D5-01 MAJOR: PM brief said PD-23 approved and not approved; D5-02 MINOR; D4-04, D4-07 not fully closed). Superseded |
| `Electoral-System-M00-M02-v2.3.2.zip` (build rc4) | `d894c06ac975f061ba3efd3462e4f920ed47917bd78b933c0e32220cd54e4e45` | **Final** (77 inventory entries, verified 2026-12-20T17:48+07:00). Corrections in package CHANGELOG §10.3a–§10.3b. Agent D confirmation: `AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc4.md` |

## Closure documents added (this directory)
- `AGENT_D_FINAL_DELTA_RECHECK.md`, `AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc3.md`, `AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc4.md` (written by Agent D; the rc3 addendum is retained outside the repository and is not published — see `PUBLICATION_CONTROL.md` §2);
- `T_LBL_03_SCOPE_SEPARATION.md`;
- `FINAL_OPEN_DECISION_REGISTER.md`;
- `PM_DECISION_BRIEFS.md`;
- `G1_G2_FINAL_REASSESSMENT.md`;
- `EVIDENCE_INDEX.md`;
- `FINAL_PM_HANDOFF.md`;
- this file.
