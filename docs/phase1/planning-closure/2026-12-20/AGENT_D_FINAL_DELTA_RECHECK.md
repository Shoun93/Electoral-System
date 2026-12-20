# Agent D — Final focused delta re-check (F-01…F-04, T-LBL-03 separation)

Reviewer: Agent D (independent QA; not an author of the package). Language: English.
This re-check is planning validation only. It does not authorise implementation, G1, or G2.

---

## 1. Scope, inputs, package identity, repository check

### 1.1 Package identity and integrity

| Item | Result |
|---|---|
| Review timestamps (`date -Iseconds`) | start 2026-12-20T17:39:04+07:00; re-verification of the current archive 2026-12-20T17:40:00+07:00; final re-check 2026-12-20T17:42:23+07:00 |
| Archive under review (CURRENT) | `/home/claude/final-closure/out/Electoral-System-M00-M02-v2.3.2.zip`, SHA-256 `f9521291e20314441ff299bdccbb298f137556992ad9129fdaeaa9d837f672f7` |
| Archive checksum check | [Verified] `sha256sum` computed value equals the `.sha256` file; `sha256sum -c` → `Electoral-System-M00-M02-v2.3.2.zip: OK`. Re-computed at 17:42:23: unchanged |
| Superseded archive (rc1) | `Electoral-System-M00-M02-v2.3.2.zip.superseded-rc1`, SHA-256 `d8bae9486e5377db0b40fb6e50c8004f45816c49992c1bbee59a377dc92959d3`. I started the review on this archive (it was then at the main path, with this checksum). The coordinator then reported it superseded during the review. I re-extracted the current archive and based **all** verdicts below on it |
| Other archive in `out/` | `…zip.superseded-incomplete-layout` (314 614 bytes; mtime 17:38:15). Not reviewed |
| Extraction | current: `/tmp/agentD.Ym39/Electoral-System-M00-M02-v2.3.2/`; rc1: `/tmp/agentD.pY7E/Electoral-System-M00-M02-v2.3.2/` |
| Internal inventory | [Verified] `sha256sum -c FILE_INVENTORY.sha256` in the package root: exit 0, 77/77 `OK`, 0 failures. The extracted tree has 78 files: the 77 listed plus `FILE_INVENTORY.sha256` itself. No unlisted file; no listed file is missing |
| Package version | [Verified] `PACKAGE_VERSION.txt`: "version: v2.3.2 (final planning closure)", "base: v2.3.1 (archive SHA-256 359fd869…6fe74)", "planning only — implementation NOT authorised" |
| Comparison base | `/home/claude/final-closure/baseline/extracted/Electoral-System-M00-M02-v2.3.1/` (inventory re-checked: 0 failures). `reviews/v2.3.1/review_D.md` is byte-identical in both packages |
| rc1 → current delta | [Verified] `diff -rq`: only `CHANGELOG.md` (+1 line, :253), `CONSISTENCY_REPORT.txt` (R6.8 note order only), `FILE_INVENTORY.sha256`, `M01_acceptance_criteria.md` (A-AC-23 :266 "(default)" → "(approved by the PM on 20 Dec 2026)"), `M02_master_workplan.md` (:5, :57, :66, :98, :99) and `generator/v232_overlay.py` changed |

### 1.2 Inputs read
- PM instruction `evidence/PM_instruction_2026-12-20_final_closure.txt` (SHA-256 `394d6d77…7008b`, mtime 2026-12-20 17:35:43 +0700): §4 (Workstream A), §5 (Workstream B), §6 (decisions table, lines 215–222).
- My earlier review `reviews/v2.3.1/review_D.md` (findings F-01…F-04 in §8).
- Every root `*.md`/`*.csv` of both packages, diffed line by line (§4 below).

### 1.3 Repository check (read-only commands only)
- [Verified] `git rev-parse HEAD` = `9be84046a8b9d8281f5e0f018794a0eeaab150e7` at the start and at the end. `git log -1`: "Merge pull request #11 from Shoun93/ci/wp-00-requirements-cryptography", 2026-12-17 14:26:37 +0700.
- [Verified] `git diff HEAD --quiet` → exit 0 (tracked files clean) at the start and at the end.
- Untracked entries (`git status --porcelain`, 6 entries; not judged further):

| Entry | mtime |
|---|---|
| `.env.example` | 2026-12-18 16:56:47 +0700 |
| `.github/workflows/demo-tests.yml` | 2026-12-18 16:05:45 +0700 |
| `demo/` | 2026-12-18 16:54:34 +0700 |
| `docs/interim/` | 2026-12-18 17:05:02 +0700 |
| `scripts/` | 2026-12-18 16:05:44 +0700 |
| `tools/` | 2026-12-18 16:54:47 +0700 |

### 1.4 Generator re-run (scratch copy only)
- Layout: `/tmp/agentD.gen.CceC/run/gen/` holds `generator/*`. `gen/pkg/` holds every package root file and `agents/`, `reviews/`, without `generator/`, `CONSISTENCY_REPORT.txt` or `FILE_INVENTORY.sha256`. A copy of `reviews/` also sits beside the scripts, because `build.py:324` reads `reviews/…` relative to its own directory.
- Repository path: **no source constant was edited.** I created a symlink `/tmp/agentD.gen.CceC/shoun93 → /home/claude/shoun93`, so `../../shoun93/electoral-system` (`validate.py:8`, `build.py:501`) resolves. The generator only reads `main.go` and runs `git -C REPO ls-files` (`validate.py:59`). It writes only inside its own directory (checked by grep for `"w"` opens).
- Two earlier attempts in other scratch dirs exited 2 (`FileNotFoundError`: first `pkg/agents/D/review_D.csv`, then `gen/reviews/v2.1/review_A.md`). Both were layout errors on my side, not package defects.
- Result of the valid run: `sh rebuild.sh` → `build.py exit=0 validate.py exit=0`, `rebuild.sh exit=0`. PROBLEMS none; LATE CHECKS none; validate errors none; catalogue 245 IDs, 226 defined, 19 pending, MSR pending 0, status `{CONTINGENT 22, MSR 122, DEFERRED 48, NOT READY 52, STRETCH 1}`.
- [Verified] Every regenerated `pkg/` file is byte-identical to the archive (`cmp`, 0 differences). `workplan_generated.md` is identical. `CONSISTENCY_REPORT.txt` is identical after `sort`; only the order of R6.8 note lines differs (set iteration order).
- Mutation tests of validator rule R6.9 (each in its own scratch copy; `validate.py` only):

| Mutation | validate.py exit | Error reported |
|---|---|---|
| T-LBL-03b added to the A-AC-03 `Tests:` line | 1 | "R6.9 STRETCH test T-LBL-03b is in the MSR test list of A-AC-03" |
| T-LBL-03b added to MSR trace row A-001 | 1 | "R6.9 STRETCH test T-LBL-03b on MSR trace row A-001" |
| MSR spec row T-LBL-03a renamed T-LBL-03b | 1 | "R6.9 STRETCH test T-LBL-03b appears in the MSR test specification"; "R6.9 MSR assertion test T-LBL-03a missing …" |

These are literal/structural checks, not semantic proof.

---

## 2. Findings

### 2.1 F-01 — Decision-list consistency, PM approvals, G1/G2 conditions — **FAIL**

**List identity (passes).** The literal string "G1, G2, PD-23, PD-01, PD-02, PD-03, PD-04, PD-06, PD-07, PD-10, PD-11, PD-14" occurs identically in:
- [Verified] `PM_DECISION_BRIEF.md:7`
- [Verified] `00_EXECUTIVE_SUMMARY.md:54`
- [Verified] `M01_open_decisions.md:5`
- [Verified] `M02_capacity_calculation.md:51` (§3a table row) and `:59` (§3a note)
- Historical copies only: `CHANGELOG.md:229`, `M02_v231_correction_report.md:129`.

`M02_master_workplan.md` does not repeat the list. It refers to "the start-of-work decisions" (:58) and to §3a for every needed-by date (:35). `M01_dependency_matrix.csv` carries per-WP dependencies, not the list. Its entries do not conflict with the list: A01 "G1; G2; PD-02(auth); PD-04; … PD-32 (… may be documented as unresolved)", A03 "G2; PD-02(auth); PD-07", B03-FC "PD-30".

**PM approvals (pass where recorded).** PD-01 = B-Defer, PD-23 = B′, PD-30 = (b) are marked APPROVED in:
- brief `:7`, `:11`, `:32`, `:74`
- exec `:54`
- register `:5`, `:40`, `:62`, `:69`
- capacity §3a `:59`
- workplan `:5`, `:57`, `:66`, `:98`, `:99`

PD-30(b) content matches the PM instruction §6 (CommitBatch, AttestEmptySet, supersede disabled; LockExpectedSet not final approval; no claim that Q-04 holds at deployment level): brief `:74`.

No other decision is marked approved. The `APPROVED` tokens outside "NOT APPROVED" were checked one by one: only these three PDs, one Vietnamese test-text token (`M01_test_catalogue.md:51`) and one findings-register text (`M00_findings_register.csv:37`). PD-02, PD-03, PD-04, PD-06, PD-07, PD-10, PD-11, PD-14 stay OPEN (brief `:7`).

**Contradictions (fail).**
1. **[Verified] `00_EXECUTIVE_SUMMARY.md:64`:** "G1: … **Open:** PD-23, PD-30, PD-03 decide the MSR boundaries." **`:65`:** "G2: … **Open:** PD-04, PD-06, PD-10, PD-11, PD-14, PD-30, PD-31 and PM approval of capacity and schedule."
   - This presents PD-23 and PD-30 as unresolved. The same file says the opposite at `:54` ("PD-23 **APPROVED** … PD-30 = (b) is **APPROVED**").
   - It also contradicts the corrected readiness rows in `M02_master_workplan.md:98` ("PD-23 = B′ … and PD-30 = (b) … are **APPROVED** …; **open**: PD-03") and `:99` (G2 open: PD-04, PD-06, PD-10, PD-11, PD-14, PD-31; capacity/schedule approval and PD-02 per-WP written authorisation not recorded).
   - Exec G2 also omits the PD-02 condition that the workplan G2 row now states.
   - So the PM-facing summary and the workplan give two different sets of G1/G2 conditions. The PM instruction §4 F-01 explicitly requires "Resolved decisions are not incorrectly presented as unresolved" and no contradictory G1/G2 conditions.
   - This is the same class of wording the author fixed in the workplan between rc1 and the current archive, but the executive summary was not changed (`diff` rc1 → current: `00_EXECUTIVE_SUMMARY.md` identical).
2. **[Verified] `PM_DECISION_BRIEF.md:3`:** "Per the PM's v2.3.1 instruction R2, **B′ is the recommended planning baseline**". **`:24`:** option-table label "**B′ (recommended planning baseline, v2.3.1)**". Both sit under the heading at `:11` that records B′ as APPROVED. The wording is not false as history, but a PM reading the table sees "recommended" for an approved option.
3. **[Verified] `M02_agent_allocation.md:37`:** "deferred (PM recommends B-Defer)". **`:41`:** PD-30 is still listed among Tier 2 decisions that "gate MSR WPs". **`00_EXECUTIVE_SUMMARY.md:59`:** Tier 2 still offers PD-30 as "(a) … / (b) close disabled, default / (c) full B03". Tiers describe dependency, so this is less severe, but it is stale.

**Presupposition wording.**
- [Verified] The older wording "PD-30 = (b) as the planning default" no longer occurs in any root md/csv except as history in `CHANGELOG.md:252`. Current text: "PD-30 = (b) is **APPROVED** …; PD-31 remains OPEN with its own needed-by date, so giving G1/G2 on 21 Dec presupposes PD-31 by that date — … [CẦN PM XÁC NHẬN]" (brief `:7`, exec `:54`, register `:5`); capacity `:59` says "PD-31 by its own date".
- "by that date" can be misread as 21 Dec. This is INFO only.

**Approval date attribution.**
- [Verified] The PM instruction §6 (lines 215–222) lists the three decisions as "Already approved decisions — Do not reopen without new evidence". It states **no approval date**.
- The package's phrase "APPROVED by the PM on 20 Dec 2026" infers the date from the instruction's file name and date. It is [Assumption], not a quoted fact.
- The PD-30 brief row also cites "§6 (final-closure package)", which is correct for the instruction file.

**Result: FAIL.** The decision list is identical where it is carried. However, exec §5 (`:64-65`) presents approved decisions as open and states G1/G2 conditions that contradict exec §4 and the workplan G1/G2 rows. The fix is text-only.

### 2.2 F-02 — A03 scope and estimate — **PASS**

| Check | Evidence | Result |
|---|---|---|
| Full A03 = 2.00 pd = MSR 1.00 + STRETCH 1.00 | [Verified] task pack `M02_task_packs.md:80` "2.0 pd full WP = 1.0 pd MSR subset (A-AC-03a) + 1.0 pd STRETCH remainder (A-AC-03b)"; `:71` "MSR subset (A-AC-03a, 1.0 pd) … STRETCH remainder (A-AC-03b, 1.0 pd; not an MSR release gate)"; dependency matrix A03 `effort_pd` 2.0, `msr_effort_pd` 1.0; workplan `:137` "2.0 (MSR 1.0)"; capacity `:19` "A03 1.0 Member 1" | consistent |
| MSR stays 19.25 pd | [Verified] own sum of `msr_effort_pd` over the 12 MSR rows = **19.25** (A01 2.25, A02 5.0, A03 1.0, A06 0.5, B01 3.5, B03-FC 1.0, B04-FC 0.5, B05 1.5, I01 1.0, I02 1.5, I03 1.0, I04 0.5); capacity `:30`; workplan `:167`; reconciliation `:7`, `:11`; scope `:13`. The generator reproduces the capacity file byte for byte | consistent |
| A-AC-03a MSR / A-AC-03b STRETCH | [Verified] `M01_acceptance_criteria.md:28` title "(A-AC-03a MSR; A-AC-03b stretch)"; `:34` "A-AC-03a (MSR …) … A-AC-03b (STRETCH, closes A-013)"; scope acceptance boundary `:13` lists "03a" only | consistent |
| `legal_label.py`, `configs/config.yaml` excluded from MSR | [Verified] task pack `:74` "STRETCH only (outside the MSR scope): …/src/legal_label.py; …/configs/config.yaml"; `:75` "configs/config.yaml (STRETCH only)"; dependency matrix "config.yaml (STRETCH only)"; workplan `:83` "A03b stretch only" | consistent |
| `predict.py` subject to PD-02 per-WP written authorisation | [Verified] task pack `:74` "predict.py (MSR; protected — needs PD-02 per-WP written authorisation)"; `:75` "authorisation NOT granted"; dependencies `:73` "PD-02(auth)" | consistent |
| Owner / estimate unchanged vs v2.3.1 | [Verified] A03 owner line `:69` not in the v2.3.1 → v2.3.2 diff; v2.3.1 estimate "2.0 pd (MSR subset 1.0 pd) [Assumption]" retained verbatim as the prefix of `:80` | unchanged |
| Escalation of the "A03 in full" question | [Verified] brief `:12`, exec `:56`, register `:7`, reconciliation `:22` with [CẦN PM XÁC NHẬN] | present |

**Result: PASS.** INFO: the "A03 in full in the MSR" question is still open with [CẦN PM XÁC NHẬN]. It is not in the 21-Dec list. PD-23 = B′ (19.25 pd) arguably settles it implicitly, but the package leaves it open, which is the conservative choice.

### 2.3 F-03 — T-XA-16, A-AC-07, option D, no weakening — **PASS**

| Check | Evidence | Result |
|---|---|---|
| T-XA-16 in A-AC-27 positive cases | [Verified] `M01_acceptance_criteria.md:300` "Positive cases: T-OS-01, T-OS-02, T-OS-09, T-OS-12 …, T-OS-13 …, T-XA-16 (export excludes the store)"; also in Tests `:302`; store §12 `M01_commitment_opening_store.md:117` lists T-XA-16 as Positive — classifications now agree | fixed |
| A-AC-07 wording reflects PD-30(b) | [Verified] `:74` title "… no batch can be closed in the release (PD-30 = b) …"; Given/When/Then `:77-79` keep the PD-30 = a variants as conditional; A-AC-23 `:266` "with PD-30 = b (approved by the PM on 20 Dec 2026)" | fixed |
| Option D ordering | [Verified] I01 task pack `M02_task_packs.md:356`: "Under PD-23 option D the order rule (I01a) must be merged before B01, B05 and A02 start, because all three depend on it." No document contradicts it. Brief option D `:26` and workplan `:59` do not repeat the rule, and PD-23 = B′ means option D is not selected | consistent (INFO) |
| No weakening vs v2.3.1 | Line-by-line review of every changed line (§4). Token counts over root md/csv, v2.3.1 → v2.3.2: `[Legal confirmation needed]` 40 → 40; `Unverified for this repo` 22 → 22; `CẦN PM XÁC NHẬN` 34 → 34; `NOT_IMPLEMENTED` 45 → 45; `not claimed at deployment level` 11 → 11; `DISABLED_PENDING_B03_Q04` 12 → 12; `authorisation NOT granted` 32 → 32; template disclaimer 11 → 11; `PASS` 171 → 171; `NOT RUN` 330 → 335 (+5, from the new T-LBL-03b entries and the CHANGELOG). Every removed line that held `[Legal confirmation needed]`, `NOT RUN` or `Unverified…` is re-added in the corresponding `+` line (removed: 3/3/1/1; added: 3/8/1/1) | no weakening found |

**Result: PASS** (text/structure level; see Limitations).

### 2.4 F-04 — Version headers, IDs, cross-references — **PASS WITH CONDITIONS**

Passes:
- [Verified] `PACKAGE_VERSION.txt` present.
- [Verified] `CHANGELOG.md` §10 (`:236-257`) documents v2.3.2: T-LBL-03 split, approvals, headers, the rc1 → final workplan/A-AC-23 fix (`:253`).
- [Verified] Headers of all edited or generated documents read v2.3.2 (21 root md files). Historical documents keep their own titles (M00 v1/v2 docs, `M02_v231_correction_report.md`, CHANGELOG "v1 → v2").
- [Verified] No dangling test IDs. Bare "T-LBL-03" (not a/b) occurs only in descriptive text: exec `:1`, `:9`; `CHANGELOG.md:240-241`; catalogue `:137` "v2.3.2 split of T-LBL-03"; and in generator overlays (`plan_data.py:110`, `review_overlay.py:42`, `v21_overlay.py:378`). `v232_overlay.py:15-26` renames those IDs, so the generated output contains no bare reference.
- Validator: "245 catalogue tests, 245 referenced tests", errors none.

Conditions (MINOR):
1. [Verified] `00_EXECUTIVE_SUMMARY.md:3` "Date: 2026-12-19" in the v2.3.2 summary; `PACKAGE_VERSION.txt` says 2026-12-20.
2. [Verified] `M02_master_workplan.md:170` heading "### v2.3.1 schedule to RC". The figures are unchanged, but the label names the previous version.
3. [Verified] `PM_DECISION_BRIEF.md:3` opens "v2.3.1 answers the PM verdict on v2.3 …" in the v2.3.2 brief. `:14` "v2.3.1 MSR = 19.25 pd" is accurate but version-labelled.
4. [Verified] `M02_capacity_calculation.md:72` "245 IDs in the v2.3 catalogue (generated)". The catalogue header is v2.3.2.
5. The superseded rc1 archive and the current archive both carry an identical `PACKAGE_VERSION.txt` ("v2.3.2 (final planning closure)") and identical headers. They are distinguishable only by archive SHA-256 and `CHANGELOG.md:253`. The PM handoff must identify the final package by SHA-256 `f9521291…72f7`.
6. INFO: time stamp "17:35 ICT" (brief/exec/register) vs "2026-12-20 17:34 ICT" (`CHANGELOG.md:238`); the instruction file mtime is 17:35:43.

**Result: PASS WITH CONDITIONS.**

### 2.5 T-LBL-03 separation (Workstream B) — **PASS WITH CONDITIONS**

| Check | Evidence | Result |
|---|---|---|
| T-LBL-03a asserts `business_status == PENDING_REVIEW`, MSR | [Verified] `M01_MSR_test_specifications.md:32`: "T-LBL-03a \| A-001 \| A-AC-03 (A-AC-03a, MSR) \| registry approved=True, mapping absent \| label resolution \| business_status == PENDING_REVIEW for every record (MSR assertion, A-AC-03a); the test makes no assertion on label_resolved …"; status "NOT RUN — current behaviour at 9be8404 not verified"; catalogue `:136` "MSR — SPECIFIED (14 fields …); NOT RUN" | yes |
| T-LBL-03a in the A-AC-03 MSR test list | [Verified] `M01_acceptance_criteria.md:37`; task pack `:78`; trace rows A-001/A-007/A-008 (`M01_track_A_traceability_matrix.csv:2`, `:8`, `:9`) | yes |
| T-LBL-03b asserts `label_resolved == False`, STRETCH | [Verified] catalogue `:137`: "Then label_resolved == False; approved=True never appears with LEGAL_UNRESOLVED as a resolved label. STRETCH only … NOT an MSR release gate; NOT RUN; not implemented" | yes |
| T-LBL-03b not in the MSR spec | [Verified] grep: no occurrence in `M01_MSR_test_specifications.md`; validator R6.9 detects insertion (mutation test) | yes |
| T-LBL-03b not in any AC's MSR test list | [Verified] only `M01_acceptance_criteria.md:38` "STRETCH tests (not an MSR release gate): T-LBL-03b"; no other AC (including I02/I04 release-gate ACs) lists it | yes |
| T-LBL-03b not on an MSR-class trace row | [Verified] only `M01_track_A_traceability_matrix.csv:14` (A-013), release_class "STRETCH (A-AC-03b; A03 remainder — not an MSR release gate)". Consistent with A-AC-03 `:34` "A-AC-03b (STRETCH, closes A-013)" | yes |
| Neither assertion removed or weakened | [Verified] old T-LBL-03 (v2.3.1 MSR spec): "label_resolved is False; approved=True never appears with LEGAL_UNRESOLVED as a resolved label (A-AC-03b stretch; in MSR asserts PENDING_REVIEW only)". Both clauses survive in T-LBL-03b; the MSR clause survives, more explicitly ("for every record"), in T-LBL-03a; same Given/When | not weakened |
| A03 estimate/owner unchanged | see §2.2 | unchanged |
| MSR gate independent of T-LBL-03b | [Verified] scope acceptance boundary `M01_scope_and_exclusions.md:13` contains "03a" only; MSR spec/AC/trace as above; catalogue totals `:255` "MSR 122 … STRETCH 1" (MSR count unchanged vs v2.3.1: 122) | yes, at document level |

Condition (MINOR):
- [Verified] The A03 task pack's Definition of Done (`M02_task_packs.md:81`) reads "All listed ACs PASS with evidence on one commit". The listed AC is A-AC-03 as a whole (`:77`), which contains A-AC-03b.
- A03 is a single WP whose MSR subset is counted in the MSR. I02 (MSR) depends on "A03" as a WP (`M01_dependency_matrix.csv:21`).
- A literal reading therefore lets the WP-level DoD wait for the STRETCH test before A03 (and through it I02) counts as done. The MSR acceptance boundary itself is correct.
- Recommended fix: state in the A03 DoD (and in the I02 dependency) that the MSR subset is done when A-AC-03a passes, and that A-AC-03b/T-LBL-03b are outside the MSR DoD.

**Result: PASS WITH CONDITIONS.**

---

## 3. Remaining issues

| ID | Severity | Description | Location | Recommended fix |
|---|---|---|---|---|
| D4-01 | **MAJOR** | Exec §5 G1/G2 lines show PD-23 and PD-30 as open. Their G1/G2 conditions contradict exec §4 (`:54`), the decision register and the corrected workplan readiness rows (`:98-99`). Exec G2 omits the PD-02 per-WP authorisation condition stated in workplan `:99` | `00_EXECUTIVE_SUMMARY.md:64-65` | Rewrite both lines to match workplan `:98-99`: G1 open: PD-03 (PD-23 = B′ and PD-30 = (b) approved 20 Dec 2026); G2 open: PD-04, PD-06, PD-10, PD-11, PD-14, PD-31, capacity/schedule approval of the staffed plan, PD-02 per-WP written authorisation. Re-run `rebuild.sh` and grep-confirm. Ideally add a build check that the exec G1/G2 lists equal the workplan rows |
| D4-02 | MINOR | "recommended" wording for B′ (already approved) | `PM_DECISION_BRIEF.md:3`, `:24` | Change to "B′ (planning baseline, APPROVED 20 Dec 2026; proposed in v2.3.1)" |
| D4-03 | MINOR | Stale "PM recommends B-Defer"; PD-30 still listed as gating / with options in tier lists | `M02_agent_allocation.md:37`, `:41`; `00_EXECUTIVE_SUMMARY.md:59` | Mark PD-01 and PD-30 as approved in these lines |
| D4-04 | MINOR | The approval date "20 Dec 2026" is not stated in the PM instruction text (§6 lines 215–222 say "Already approved", no date) | brief `:7`, `:11`, `:32`, `:74`; exec `:54`; register `:5`, `:40`, `:62`, `:69`; capacity `:59`; workplan `:5`, `:66`, `:98-99`; AC `:266` | Reword to "recorded as approved in the PM instruction dated 2026-12-20 (§6)", or obtain the actual approval date from the PM [CẦN PM XÁC NHẬN] |
| D4-05 | MINOR | A03 DoD "All listed ACs PASS" covers A-AC-03b too, which can couple the MSR subset (and I02's dependency on A03) to the STRETCH test | `M02_task_packs.md:81`; `M01_dependency_matrix.csv:21` | Split the DoD into an MSR part (A-AC-03a, T-LBL-03a and the other MSR tests) and a STRETCH part (A-AC-03b, T-LBL-03b); let I02 depend on "A03 MSR subset" |
| D4-06 | MINOR | Version/date residues: exec "Date: 2026-12-19"; workplan heading "v2.3.1 schedule to RC"; brief intro "v2.3.1 answers …"; capacity "v2.3 catalogue" | exec `:3`; workplan `:170`; brief `:3`; capacity `:72` | Update the labels; figures need no change |
| D4-07 | MINOR | rc1 and the final archive self-identify identically (same `PACKAGE_VERSION.txt` and headers) | `PACKAGE_VERSION.txt`; `out/` | Identify the final package in the PM handoff and evidence index by SHA-256 `f9521291e20314441ff299bdccbb298f137556992ad9129fdaeaa9d837f672f7`; optionally add a build/rc identifier to `PACKAGE_VERSION.txt` |
| D4-08 | INFO | "presupposes PD-31 by that date" can be read as 21 Dec | brief `:7`, exec `:54`, register `:5` | Use "by its own needed-by date (§3a)", as capacity `:59` does |
| D4-09 | INFO | Time stamp 17:35 vs 17:34 ICT for the same instruction | `CHANGELOG.md:238` vs brief/exec/register | Align |
| D4-10 | INFO | Option D order-rule note is only in the I01 task pack, not in the brief option D row; moot while PD-23 = B′ | `M02_task_packs.md:356`; brief `:26` | Optional one-clause addition to the brief |
| D4-11 | INFO | `out/` also contains `…superseded-incomplete-layout` (not reviewed) | `/home/claude/final-closure/out/` | Keep it out of the PM handoff or label it clearly |

---

## 4. Overall verdict: **FAIL**

- F-01: **FAIL** (D4-01, MAJOR).
- F-02: **PASS**.
- F-03: **PASS**.
- F-04: **PASS WITH CONDITIONS** (D4-06, D4-07).
- T-LBL-03 separation: **PASS WITH CONDITIONS** (D4-05).

No control was weakened relative to v2.3.1, and the T-LBL-03 split is structurally sound. However, the PM instruction requires that resolved decisions are not presented as unresolved and that G1/G2 conditions do not contradict each other. The executive summary §5 violates both.

D4-01 is a text-only fix and does not change any effort, date or control. After D4-01, plus D4-02…D4-07 if the PM wants them, a grep-level confirmation together with one `rebuild.sh` run (exit 0) suffices. No full re-review is needed.

---

## 5. Limitations

- All checks are static: file reading, `diff`, `grep`, token counts, CSV sums, one generator re-run and three validator mutation tests in scratch copies. Text and structure checks do not prove semantic consistency of narrative documents, correctness of the schedule model, or that the planned controls would work when implemented.
- No application code, test, build, `go` command or deployment was run. Every implementation test in the package remains **NOT RUN**, and nothing here is implementation evidence.
- The generator re-run used a symlink to the repository and a copy of `reviews/` beside the scripts (layout only; no code edited). Its byte-identical output proves reproducibility of the generated files, not their correctness.
- I did not have the original PM verdict on v2.3.1, only the PM instruction of 2026-12-20. The approval date of PD-01/PD-23/PD-30 could not be verified (D4-04).
- The two `…superseded…` archives were not reviewed beyond their checksums. The rc1 tree was used only to compute the rc1 → final delta.
- G1/G2 readiness, PD-02…PD-14 substance, `FINAL_OPEN_DECISION_REGISTER.md`, `PM_DECISION_BRIEFS.md` and `T_LBL_03_SCOPE_SEPARATION.md` (outside the package) were not in my scope and were not reviewed.

This re-check is planning validation only. It does not authorise implementation, G1, or G2.

The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template.
