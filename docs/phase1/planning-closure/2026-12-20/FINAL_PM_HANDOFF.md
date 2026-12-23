# Final PM handoff — planning closure (20 Dec 2026, 17:50 +07:00)

**Final status: PLANNING CLOSURE INCOMPLETE — IMPLEMENTATION HOLD.**

**Update 2026-12-22 (documentation only).** This handoff is a snapshot of 20 Dec 2026, and the final status line above is kept. The PM decided the following later (instructions received 2026-12-21 19:13 +07:00, 2026-12-22 00:53 +07:00 and 2026-12-22 17:51 +07:00):
- **G1 = APPROVED WITH CONDITIONS** under PD-03 Option C. This is planning readiness only.
- **G2 = NOT APPROVED** at that time; it was approved later (fifth update). PD-05 and PD-31 are not G2 prerequisites. PD-05 was the start gate of A02 until the PM lifted it for synthetic data (fourteenth update). PD-31, the start gate of B04-FC, was decided later (third update).
- **PD-03 = Option C**, for research and synthetic data in Phase 1 only. This selection does not prove compliance with Q-11. **Q-11 compliance remains unresolved:** no verified PM record states whether PDC satisfies Q-11 [CẦN PM XÁC NHẬN]. L-001 remains an OPEN, unresolved residual risk.
- **Image filenames** must be removed from CSV output (PD-03 condition 3; A-003, A02): implemented in A02 (PR #33), accepted with fake models and synthetic data (fourteenth update).
- **Real election images or data** must not be used before legal confirmation under Q-12 and the salt-custody upgrade to an external secret manager/KMS or custody separation. Q-12: `[LEGAL CONFIRMATION REQUIRED] — Cấm sử dụng ảnh/dữ liệu bầu cử thật trước khi có kết luận pháp lý; toàn bộ kiểm thử hiện tại chỉ chạy trên dữ liệu giả lập.`
- **A01** (fail-closed handling of a missing or empty `BALLOT_SALT_KEY`; removal of the unsafe local fallback key): Required before A01 acceptance — code merged to `main` in PR #13 (`844e22d`, 2026-12-22) without a PD-02 authorisation; not accepted at that time. The later conditional PD-02 grant is not retroactive. A01 was corrected in PR #17, #22, #23 and #33, and accepted on 2026-12-23 at 19:39 with fake models and synthetic data.
- **PD-02 is GRANTED CONDITIONALLY** (third update). It is in effect for A01 and A03-MSR (sixth update) and for B01 and B05 (eighth update) and for B03-FC (tenth update) and for B04-FC (twelfth update) and for A02 (fourteenth update). I01 has zero protected files, stays outside the PD-02 authorisation list and needs no separate protected-file authorisation. I01a (sixth update) and I01b (twelfth update) were started separately.
- **WP starts:** see the sixth update.
- **Schedule:** the 22 Dec start milestone is MISSED under the old B′ model, and the old B′ dates are historical. The replacement is plan K, approved later (third update). It is relative to T0, which is 2026-12-22 (sixth update). By the approved model, T0 + 14 working days is 13 Jan 2027. This is an estimate, not a commitment: it holds only if the other WPs start when plan K needs them.
- **Second update, PM decisions received 2026-12-22 19:31, 20:08 and 20:10 +07:00** (record: `PM_DECISION_RECORD_DESIGN_NOTE_B01_2026-12-22.md`, external archive): the ledger design note B01, revision 3, is APPROVED as design baseline. PD-04, PD-06, PD-07, PD-10, PD-11 and PD-14 = option (a). A-009 is to be fixed inside A03 (+0.5 person-day). None of this is a G2 approval, a PD-02 authorisation or a start instruction.
- **Notice, 2026-12-22:** PR #13 merged code labelled I01a, A01, A02 and an opening store to `main` (`844e22d`, 19:31 +07:00). It changes the protected files `main.py` and `src/secrets_store.py`. No G2 approval, PD-02 authorisation, PD-05 legal confirmation or start instruction for it is recorded in these documents. The merge is not an acceptance. **PM decision received 2026-12-22 20:38 +07:00: option K.** The code stayed on `main` as NOT ACCEPTED at that time and was to be corrected through each WP; I01a, A01 and A02 were accepted later, each within its stated limits. This is not a retroactive approval.
- **Third update, PM decisions received 2026-12-22 20:38 +07:00** (record: `PM_DECISION_RECORD_APPROVAL_PACKAGE_2026-12-22.md`, external archive): test addendum revision 2 APPROVED (G2-1); PD-02 GRANTED CONDITIONALLY per WP, with no effect until G2 is approved and a start instruction for that WP exists; PD-31 = (a); T-DCF-09, T-ACF-07, T-ACF-10 and T-ACF-11 accepted as NOT RUN in the MSR, with the limit stated in the release notes; DD-01 to DD-03 accepted; plan K, most likely scenario (RC = T0 + 14 working days) APPROVED and the 1 Jan 2027 deadline dropped; Members 1 to 3 and FTE 0.7 set. G2 stayed NOT APPROVED, because the operator attestation, the Lead and the PM's G2 decision were missing.
- **Fourth update, PM decisions received 2026-12-22 20:53 +07:00** (record: `PM_DECISION_RECORD_G2_PENDING_ITEMS_2026-12-22.md`, external archive): the Lead is Member 2, and the PM merges the Lead's own pull requests (G2-6 met); agents may write code for a WP once its PD-02 authorisation is in effect and its start instruction exists (I01a and I01b: G2 and a start instruction); I01a also covers `src/fabric_integration.py` and `src/commitment.py`; correction E-2 (T-LS-05) and the two A01 values for `config.yaml` are approved. G2 stayed NOT APPROVED at that time: the PM wrote `[DUYỆT` (opening bracket left in), but the operator attestation, which the PM instruction of 20:18 requires for G2-5, was missing and not waived. No start instruction was given.
- **Fifth update, PM decision received 2026-12-22 21:00 +07:00** (record: `PM_DECISION_RECORD_G2_APPROVAL_2026-12-22.md`, external archive): **G2 is APPROVED.** The PM waived the operator attestation; it was not received. No check for old run directories or fallback key files on operator machines is recorded. If an old run directory is found, A-001 becomes P0 and `predict.py` must be disabled until A03 merges. No start instruction existed at that time.
- **Sixth update, PM instruction received 2026-12-22 21:16 +07:00** (record: `PM_DECISION_RECORD_START_INSTRUCTIONS_2026-12-22.md`, external archive): **I01a, A01 and A03-MSR are started; T0 = 2026-12-22.** PD-02 was in effect for A01 and A03-MSR only at that time. The PM confirmed the waiver of the operator attestation, also for the start of A03-MSR. No other WP could start, and nothing was accepted at that time.
- **Seventh update, PM decision received 2026-12-22 about 22:31 +07:00** (record: `PM_DECISION_RECORD_I01A_ACCEPTANCE_2026-12-22.md`, external archive): **I01a is ACCEPTED FOR UNIT/CONTRACT SCOPE:** only the `fabric_batch.json` data contract (PR #16), on synthetic data. The real pipeline and Fabric are not verified; producer-side verification is deferred to A02. B01 and B05 may now receive their start instructions; neither was started at that time. A01 is merged but INCOMPLETE (T-FC-06, T-LS-07 NOT MET at that time). A03-MSR is merged, PASS at unit level, accepted later (eighth update). PR #10 (`.gitignore`) is merged.
- **Eighth update, PM decision received 2026-12-22 22:51 +07:00** (record: `PM_DECISION_RECORD_START_B01_B05_2026-12-22.md`, external archive): **B01 and B05 are started**; PD-02 is in effect for them. A01 may also change `tests/test_ai_pipeline_privacy.py` (T-FC-06) and `predict.py` (T-LS-07 only). **A03-MSR is ACCEPTED at unit level**; A-009 stays OPEN, mitigated. The merge of PR #10 was intended and its freeze is lifted. The resulting work was in open pull requests at that time, not accepted: #20 (B01), #21 (B05), #22 (A01). B01 must not reach any channel without B03-FC.
- **Ninth update, PM decision received 2026-12-22 23:22 +07:00** (record: `PM_DECISION_RECORD_CSV_NO_OVERWRITE_2026-12-22.md`, external archive): `predict.py --csv` must refuse an existing target; `tests/test_verdict_separation.py` is added to the A01 scope for this. Implemented in PR #23: not merged at that time, not accepted. PR #19 to #22 are merged: B01, B05 and the rest of A01 are on `main` (`d5a2bee`), not accepted at that time, with unit-level evidence only. `main` had to stay off every channel until B03-FC was merged.
- **Tenth update, PM instruction received 2026-12-23 00:07 +07:00** (record: `PM_DECISION_RECORD_START_B03-FC_2026-12-23.md`, external archive): **B03-FC is started**; PD-02 is in effect for it. Implemented in PR #25: not merged and not accepted at that time. It disables `CommitBatch`, `AttestEmptySet` and `ProposeSupersedeExpectedSet`, so no batch can be closed. A-AC-07 passes at unit level on that commit; A-AC-23 was INCOMPLETE at that time, because the release text on locks was missing (text added later in PR #25; not closed until confirmed on `main`, eleventh update). PR #23 and #24 are merged. **The merge of PR #25 alone does not permit deployment: that needs its own PM instruction and a fresh channel, and Fabric tests are NOT RUN.**
- **Eleventh update, PM decision received 2026-12-23 00:34 +07:00** (record: `PM_DECISION_RECORD_B03-FC_TEXT_AND_ACCEPTANCE_2026-12-23.md`, external archive): the outdated texts are corrected in PR #25 (`ca23ba5`), so A-AC-23 and A-AC-07 pass at unit level on that commit. **B05, B01 and B03-FC were not accepted at that time.** B04-FC was not started at that time; only its preparation was allowed. **A02 stayed blocked** at that time. A repository admin was to switch on branch protection (replaced, twelfth update).
- **Twelfth update, PM decisions received 2026-12-23 02:27 and 13:06 +07:00** (records: `PM_DECISION_RECORD_START_B04-FC_2026-12-23.md`, `PM_DECISION_RECORD_ACCEPT_B05_B01_B03-FC_START_I01b_2026-12-23.md`, external archive): **B05, B01 and B03-FC are ACCEPTED at unit level, on synthetic data,** on `main` `ee540ba`; A-AC-07 and A-AC-23 PASS there. PR #25 to #27 are merged, so no batch can be closed with the chaincode on `main`. **B04-FC and I01b are started:** B04-FC tests are on `main`, its release text is in PR #29; I01b is in PR #28; `docs/stride.md` line 11 is in PR #30. None of these was accepted at that time. **Branch protection is not switched on;** the rules are kept by process and mandatory review. **A02 and I02 were blocked** by PD-05 at that time. Merging does not permit deployment, and Fabric tests are NOT RUN.
- **Thirteenth update, PM decisions received 2026-12-23 13:22, 13:26 and 13:27 +07:00** (records: `PM_DECISION_RECORD_PR28-31_B04-FC_I01b_2026-12-23.md`, `PM_DECISION_RECORD_ACCEPT_B04-FC_I01b_PD-05a_2026-12-23.md`, external archive): **B04-FC and I01b are ACCEPTED at unit level, on synthetic data,** on `main` `17dbe63`. PR #28 to #31 are merged. A-AC-24 PASS at unit level; A-AC-19 stays INCOMPLETE. One GitHub account may open and merge pull requests in this phase; the independent technical review stays mandatory and is recorded before the merge. **PD-05: the PM chose option (a)**, synthetic data only. The legal confirmation is not received, so **A02 and I02 were blocked** at that time `[Legal confirmation needed]`. A01 was INCOMPLETE at that time. Fabric and the real pipeline are NOT RUN.
- **Fourteenth update, PM decisions received 2026-12-23 13:36 and 19:39 +07:00** (records: `PM_DECISION_RECORD_START_A02_SYNTHETIC_PD-09_2026-12-23.md`, `PM_DECISION_RECORD_ACCEPT_A02_A01_PD-09B_CONFIG_2026-12-23.md`, external archive): **A02 was started on synthetic data only;** the legal confirmation of PD-05 is not received and stays required before any real ballot. **A02 and A01 are ACCEPTED with fake models and synthetic data,** on `main` `25451b9` (PR #33): A-AC-02, A-AC-26 and A-AC-27 reported PASS at that level (A-AC-02 wrongly, see the fifteenth update); T-XA-04 and T-XA-12 NOT RUN; A-AC-19 stays INCOMPLETE. **PD-09: option B** (history kept; one CSV file corrected in PR #35; release-notes text planned in I03). `data.origin` in `config.yaml` is allowed (PR #34). **Training and OOF are not allowed.** The one-account exception also covers PR #25 to #27. I02 was blocked at that time (fifteenth update).
- **Fifteenth update, PM decisions received 2026-12-23 20:42 and 22:14 +07:00** (records: `PM_DECISION_RECORD_START_I02_SYNTHETIC_2026-12-23.md`, `PM_DECISION_RECORD_PREDICT_CONSOLE_OPTION_A_2026-12-23.md`, external archive): **Correction: T-XA-13 was not met when A02 was accepted;** `predict.py` printed which boxes were marked on each ballot. Corrected in PR #38 (merged 22:08). T-XA-13 now passes with fake models and synthetic data on `main` `2ba1c1a`. A-AC-02 as a whole stays INCOMPLETE: the limits are not yet in the release notes (I03), and `predict.py` still prints the label and the confidence of each ballot. The PM was asked whether the acceptance of A02 stands for that commit (answered: yes, sixteenth update). **I02 is started on synthetic data only;** result in PR #39, not merged and not accepted at that time: 130 tests, 121 PASS, 9 NOT RUN, 0 FAIL. A-AC-20 is INCOMPLETE until the run on the release-candidate commit. **Console of `predict.py`: option (a)**, label and confidence of each ballot stay visible, for synthetic data only; option (b) is mandatory before any real data. PR #34 to #37 are merged. A06, I03 and I04 were not started at that time.
- **Sixteenth update, PM decision received 2026-12-23 22:25 +07:00** (record: `PM_DECISION_RECORD_ACCEPT_I02_A02_CORRECTION_START_A06_I03_2026-12-23.md`, external archive): **I02 is ACCEPTED on synthetic data** (`main` `48909f2`; A-AC-20 stays INCOMPLETE). **The acceptance of A02 stands; A-AC-02 is INCOMPLETE** (points (6) and (8)). The console of `predict.py` may also show the reason and the number of marked boxes, for synthetic data only; with 0 or 5 marked boxes the number shows every marked position. **A06 is started, then I03;** I04 is not. I03 leaves PD-32 and the accepted-risk list of P1 findings open for the PM.

The seven PD-03 conditions and the full records are in `FINAL_OPEN_DECISION_REGISTER.md`.

Planning validation is done: Agent D gives PASS WITH CONDITIONS. G1 is APPROVED WITH CONDITIONS (historical status on 20 Dec: assessed NOT APPROVED, with PD-03 open). G2 is APPROVED since 2026-12-22 21:00 +07:00; the PM waived the PD-07 operator attestation. Implementation of a WP still needs its own written start instruction.

## 1. Package integrity
- Final package: `out/Electoral-System-M00-M02-v2.3.2.zip`, build rc4.
- Identify it by SHA-256: **`d894c06ac975f061ba3efd3462e4f920ed47917bd78b933c0e32220cd54e4e45`**.
- Inventory 77/77 OK, checked by the author and independently by Agent D.
- Base v2.3.1 `359fd869…74fe74`: 75/75 OK.
- Four earlier v2.3.2 builds are kept as `superseded-*`; none was overwritten.
- Repository: HEAD `9be8404…` (PR #11 merged); tracked files clean; PR #10 untouched; no git operation (as of 2026-12-20, before PR #12 was published).

## 2. Agent D verdict
- **Overall: PASS WITH CONDITIONS** (`AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc4.md`).
- Per finding: F-01 PASS WITH CONDITIONS; F-02 PASS; F-03 PASS; F-04 PASS; T-LBL-03 PASS.
- Path to this verdict: rc2 FAIL (D4-01 MAJOR) → rc3 FAIL (D5-01 MAJOR) → rc4 PASS WITH CONDITIONS.
- Open condition **D6-01 (MINOR, text only)**: the package sentence "giving G1/G2 on 21 Dec presupposes PD-31 by its own date" names only PD-31. Three G2 items (as of 20 Dec) have later needed-by dates:
  - ledger design note — 24 Dec;
  - PD-05 — 30 Dec;
  - PD-31 — 8 Jan.

  **None of the three is needed by 21 Dec.** The package text was not changed again after Agent D's last review. This clarification stands in the handoff instead.

## 3. T-LBL-03
- T-LBL-03a (MSR, A-AC-03a): `business_status == PENDING_REVIEW`.
- T-LBL-03b (STRETCH, A-AC-03b): `label_resolved == False`; not an MSR gate.
- Neither assertion was removed or weakened.
- A03 MSR/STRETCH paths and Definition of Done are separated.
- Unchanged by this split: MSR 19.25 pd; A03 2.0 pd = 1.0 MSR + 1.0 STRETCH. (The A-009 decision of 2026-12-22 later added 0.5 pd: A03 MSR 1.5, MSR total 19.75; the A02 additions are estimated at +0.5 pd `[Assumption]`, which gives 20.25 pd if I01a, A01 and A02 are done in full.)
- Both tests NOT RUN. Details: `T_LBL_03_SCOPE_SEPARATION.md`.

## 4. Decisions
- APPROVED (per PM instruction received 20 Dec 2026): PD-01 = B-Defer, PD-23 = B′, PD-30 = (b).
- Due by the end of Mon 21 Dec for B′ (historical deadline, now passed; of these, only G1 and PD-03 were decided before it ended, in the PM instruction received 2026-12-21 19:13 +07:00): G1, G2, PD-02, PD-03, PD-04, PD-06, PD-07, PD-10, PD-11, PD-14.
- Later (dates of the old B′ model, historical; new dates follow from T0 under plan K, approved 2026-12-22 20:38 +07:00):
  - ledger design-note approval — 24 Dec (approved 2026-12-22 19:31 +07:00);
  - PD-05 `[Legal confirmation needed]` — 30 Dec;
  - PD-31 — 8 Jan (decided 2026-12-22 20:38 +07:00);
  - PD-32 `[Legal confirmation needed]` — 14 Jan;
  - legal basis for opening commitments `[Legal confirmation needed]` — before any real opening;
  - Fabric/Q-04 at deployment level — NOT VERIFIABLE.
- Register and briefs: `FINAL_OPEN_DECISION_REGISTER.md`, `PM_DECISION_BRIEFS.md`.

## 5. G1 / G2 status
- **G1: APPROVED WITH CONDITIONS** (PM decision under PD-03 Option C, 2026-12-21/22; planning readiness only). Historical status on 20 Dec: assessed NOT APPROVED, because PD-03 was open and decided an MSR boundary.
- **G2: APPROVED** (PM decision received 2026-12-22 21:00 +07:00). The operator attestation on old run directories (PD-07, G2-5) was waived, not received. G2-6 is met (Lead named 2026-12-22 20:53 +07:00). PD-02 (conditional), G2-1, the schedule, the member allocation and FTE were decided on 2026-12-22 at 20:38 +07:00. PD-04, PD-06, PD-07, PD-10, PD-11, PD-14 and the ledger design note were closed on 2026-12-22. PD-05 and PD-31 were in this set on 20 Dec. PD-05 was the start gate of A02 until 2026-12-23 13:36; PD-31 is decided.
- Details: `G1_G2_FINAL_REASSESSMENT.md`.

## 6. B′ schedule impact
These are planning estimates of 20 Dec, not commitments. The end-of-21-Dec deadline has passed, and the 22 Dec start milestone is MISSED. By this model B′ can no longer be met. The PM approved plan K on 2026-12-22 at 20:38 +07:00 (RC = T0 + 14 working days, most likely scenario). The lines below are historical.
- If the start-of-work decisions arrive by the end of 21 Dec: expected RC 18 Jan 2027, PM acceptance 19 Jan, buffer 0.93 working days.
- If they arrive on 22 Dec: RC 19 Jan, and B′ is missed.
- If PD-03 = A or B: B07 adds ≥ 2.0 pd, and B′ is missed.

## 7. Legal and security blockers
- Legal:
  - PD-05 (identity fields in synthetic images, A-006);
  - PD-32 (retention, small-cell threshold, AUDIT_RESTRICTED readers);
  - legal basis for opening commitments.
- Security, open:
  - B-002 (P0);
  - B-026 (P1): open. On `main` since PR #25 (read at `718e4bd`), `CommitBatch`, `AttestEmptySet` and `ProposeSupersedeExpectedSet` return `DISABLED_PENDING_B03_Q04` as their first statement. It is not reachable through that chaincode, but another chaincode package can leave out the guard (not tested). B03-FC is accepted at unit level only. Source-level reachability does not by itself establish practical exploitability on a deployed Fabric network;
  - A-009 (P1): **OPEN**. Mitigated at unit level by A03-MSR (PR #18, accepted at unit level), not removed. It was DEFERRED to A05 on 20 Dec;
  - L-001 (P1): OPEN, unresolved residual risk, accepted for research and synthetic data in Phase 1 only (PD-03 Option C).
- Q-04 is not claimed at deployment level: the lifecycle MAJORITY policy and per-organisation packages are both [Unverified for this repo].
- PD-30(b) is implemented in the chaincode on `main` since PR #25: closing, empty-set attestation and supersede are disabled there. These documents change no source code and enable nothing.

## 8. PM actions
0. PR #13 is decided (option K). Branch protection for `main` is not switched on (PM 2026-12-23 02:27, confirmed 13:06); the rules are kept by process and mandatory review. One account may open and merge pull requests in this phase (PM 2026-12-23 13:26).
1. Closed on 2026-12-22 21:00 +07:00: the PM waived the operator attestation (PD-07). A voluntary check is still advised. PD-03, PD-04, PD-06, PD-07, PD-10, PD-11 and PD-14 are decided.
2. Closed on 2026-12-22 20:53 +07:00: the Lead is named. The PM merges the Lead's own pull requests. The rule of 2026-12-22 to use an account that did not open them is not applied in this phase (PM 2026-12-23 13:26).
3. Closed on 2026-12-22 20:53 +07:00: agents may write code under the stated conditions, and I01a covers the two extra files.
4. Closed on 2026-12-22 21:00 +07:00: G2 is approved. The first start instructions were given at 21:16 (I01a, A01, A03-MSR). The others follow, one per WP. At 22:51 the PM started B01 and B05, extended A01 and accepted A03-MSR. On 2026-12-23 the PM started B03-FC, B04-FC and I01b, and accepted B05, B01, B03-FC, B04-FC and I01b at unit level (A-AC-19 as a whole stays INCOMPLETE). The PM also started A02 on synthetic data, and accepted A02 and A01 with fake models. The PM accepted I02 and started A06 and I03 (22:25). Next for the PM: merge or reject the I03 pull request; answer the accepted-risk list of P0 and P1 findings in the release notes, and decide on the findings that block release readiness (M02 section 6); obtain PD-32 and LB-OPEN; then start I04. The legal conclusion on PD-05 stays required before any real ballot. The design note had to be approved before the G2 request (PM instruction received 2026-12-22 18:52 +07:00); that approval was given on 2026-12-22 at 19:31 +07:00. G1 is decided.
5. Obtain legal confirmation for PD-05 (the PM chose option (a) on 2026-12-23) before any real ballot image is used. Schedule PD-32 and the legal basis for opening commitments.
6. Implementation requires a separate, explicit written PM instruction naming the WP. Commits, pushes, PRs, merges and deployment each need their own instruction.

## Authorisation boundary
This handoff does not authorise implementation. The PM approved G1 and G2 separately.
- No repository file, branch, PR or workflow was changed by the planning and evidence work (as of 2026-12-20, before PR #12 was published). The later publication and corrections of these documents are recorded in `PUBLICATION_CONTROL.md`.
- No authorisation flag was changed. No training or OOF was run.
- Accepted execution evidence exists for I01a (unit/contract scope), A03-MSR, B05, B01, B03-FC, B04-FC and I01b (unit level), and A01 and A02 (fake models, synthetic data; A02 with A-AC-02 INCOMPLETE) and I02 (synthetic data) only. All tests were NOT RUN on 20 Dec.

The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template.
