# G1 / G2 final reassessment (Workstream D)

Assessed: Sun 2026-12-20 17:35 +07:00, against package v2.3.2 and the PM instruction of 20 Dec 2026.

This is an evidence-based assessment by the planning team. **The document itself is an assessment, not a PM gate decision, and it grants no authorisation.** The G1 approval recorded below is a formal PM gate decision, made by the PM in writing. This document does not grant G2 approval or implementation authorisation. G1 and G2 are decided by the PM only. Neither verdict, nor any later PM approval of G1/G2, authorises implementation, commits, pushes, PRs or deployment.

**Update 2026-12-22 (documentation only).** This update records later PM decisions (PM written instruction received 2026-12-21 19:13 +07:00; exact Q-12 definition and documentation scope confirmed in the PM instruction received 2026-12-22 00:53 +07:00):
- **G1 = APPROVED WITH CONDITIONS** under PD-03 Option C.
- **G2 = NOT APPROVED** at that time; approved later (fifth update).
- Conditional G2 option B: PD-05 is an A02 start gate and PD-31 a B04-FC start gate; neither is a G2 prerequisite.
- PD-02 stayed OPEN at that time, with the I01 exception (zero protected files).
- Q-11 compliance remains unresolved, and the 22 Dec start milestone is MISSED under the old B′ model (PM instruction received 2026-12-22 17:51 +07:00).

**Second update 2026-12-22 (documentation only).** PM decisions received 2026-12-22 19:31, 20:08 and 20:10 +07:00 (record: `PM_DECISION_RECORD_DESIGN_NOTE_B01_2026-12-22.md`, external archive):
- The ledger design note B01, revision 3, is approved as design baseline. PD-04, PD-06, PD-07, PD-10, PD-11 and PD-14 are decided.
- G2 was still NOT APPROVED at that time. The design-note approval is not a G2 approval, a PD-02 authorisation or a start instruction.

**Third update 2026-12-22 (documentation only).** PM decisions received 2026-12-22 20:38 +07:00 (record: `PM_DECISION_RECORD_APPROVAL_PACKAGE_2026-12-22.md`, external archive; see `EVIDENCE_INDEX.md`):
- G2-1: the MSR test addendum, revision 2, is APPROVED. All its tests stay NOT RUN.
- PD-02: GRANTED CONDITIONALLY, one per WP, for A01, A02, A03-MSR, B01, B03-FC, B04-FC and B05. **It has no effect until G2 is approved and a start instruction for that WP exists.**
- PD-31 = option (a).
- T-DCF-09, T-ACF-07, T-ACF-10 and T-ACF-11 are accepted as NOT RUN in the MSR. The release notes must state this limit.
- DD-01 to DD-03 are accepted (conflicts C-1 to C-3). B03-FC and B04-FC keep their approved scope; missing, empty and invalid configuration is verified in A01. Duplicate counting across batches is covered by B01 plus B03-FC. Tests that need real concurrency (T-DUP-07, T-DUP-15) stay NOT RUN until a Fabric host exists. Partial transaction failure, dependency failure, recovery and retry are not covered and need a test or a recorded limit.
- Schedule: plan K, most likely scenario (RC = T0 + 14 working days) is APPROVED. The deadline of 1 Jan 2027 is dropped. T0 is the day on which G2, PD-02 and the start instruction all exist, so no calendar date existed at that time.
- Members 1 to 3 are named in the external record. FTE is 0.7: the value was received in brackets and matches the approved plan K scenario.
- Branch protection for `main`: ON. **Not done at the time of recording;** a repository admin had to set it (replaced on 2026-12-23, see the twelfth update).
- **Open for G2 at that time:** the operator attestation (G2-5), the name of the Lead (G2-6) and the PM's own G2 decision.
- **Returned without a choice (decided in the fourth update):** whether agents may write code for authorised WPs; whether I01a also covers `src/fabric_integration.py` and `src/commitment.py` (changes I01a-AC-11).

**Fourth update 2026-12-22 (documentation only).** PM decisions received 2026-12-22 20:53 +07:00 (record: `PM_DECISION_RECORD_G2_PENDING_ITEMS_2026-12-22.md`, external archive):
- **G2 stayed NOT APPROVED at that time.** The PM wrote `[DUYỆT` for G2 (opening bracket left in). The operator attestation was not supplied: its field still held the template text. The PM instruction received 20:18 keeps the attestation as a required G2-5 item until it is received and verified, and the text of 20:53 did not waive it.
- G2-6 is met. The Lead is Member 2. The PM approves and merges the pull requests that the Lead writes. Plan K was not recalculated for this choice; it leaves Member 2 less than one working day of slack.
- Agents may write code for a WP once its PD-02 authorisation is in effect and its start instruction exists. I01a and I01b need only G2 and a start instruction. The PM text names no rule for the other WPs without protected files (I02, I03, I04, A06).
- I01a also covers `src/fabric_integration.py` and `src/commitment.py`; I01a-AC-11 is changed to match (criteria revision 5).
- Correction E-2 (T-LS-05) is approved: synthetic input may stay in the work tree only if git ignores it. NOT RUN.
- A01 values for `config.yaml` are approved: `results_dir: ../../../electoral-local/results` and `processed_npz: ../../../electoral-local/processed/dataset.npz`. Not implemented.
- A02 stays blocked until legal confirmation of PD-05 `[Legal confirmation needed]`. No start instruction was given at that time.

**Fifth update 2026-12-22 (documentation only).** PM decision received 2026-12-22 21:00 +07:00 (record: `PM_DECISION_RECORD_G2_APPROVAL_2026-12-22.md`, external archive):
- **G2 is APPROVED.** The PM wrote: `miễn xác nhận g2 tiếp tục làm việc`. The planning team reads this as a waiver of the operator attestation, so the approval written at 20:53 takes effect. The PM confirmed this reading at 21:16. The attestation is **waived, not received**.
- No check for old run directories or fallback key files on operator machines is recorded. If an old run directory is found, A-001 becomes P0 and `predict.py` must be disabled until A03 merges.
- No WP could start at that time. Each WP needs its own written start instruction, and its PD-02 authorisation takes effect only with that instruction.

**Sixth update 2026-12-22 (documentation only).** PM instruction received 2026-12-22 21:16 +07:00 (record: `PM_DECISION_RECORD_START_INSTRUCTIONS_2026-12-22.md`, external archive):
- **Start instructions exist for I01a, A01 and A03-MSR.** T0 = 2026-12-22, by the definition in section 7 of the approval package (the PM text does not name T0). The PD-02 authorisations of A01 and A03-MSR are in effect; I01a has no protected file. Every other WP waited for its own start instruction at that time.
- The PM confirmed the waiver of the operator attestation by name and extended it to the start of A03-MSR. The attestation was not received.
- I01a writes `schema_version` as the integer `1` in `src/fabric_integration.py`.
- Nothing was accepted at that time. Each WP must use its own branch and pull request, and a person other than its author merges it (one account allowed since 2026-12-23 13:26, see the thirteenth update). The start of A01 does not remove its dependency on I01a.

**Seventh update 2026-12-22 (documentation only).** PM decision received about 22:31 +07:00 (record: `PM_DECISION_RECORD_I01A_ACCEPTANCE_2026-12-22.md`, external archive), and the state of `main` at `4acb9ce`:
- **I01a is ACCEPTED FOR UNIT/CONTRACT SCOPE:** only the `fabric_batch.json` data contract (PR #16), checked on synthetic data. The real pipeline and a real Fabric network are not verified, and this is not end-to-end evidence. Current pipeline order compliance: NOT VERIFIED. Actual producer-side order verification: DEFERRED TO WP A02.
- The dependency of B01 and B05 on I01a is satisfied. B01 and B05 were not started at that time: the PM kept the condition of a separate start instruction for each WP. They were started at 22:51, see the eighth update.
- PR #15 to #18 are merged. Merging is not acceptance. **A01: INCOMPLETE** (T-FC-06 and T-LS-07 NOT MET at that time. T-FC-06 needs `tests/test_ai_pipeline_privacy.py`; T-LS-07 needs the protected file `predict.py`, so PD-02 for A01 had to be extended; the PM extended it at 22:51, see the eighth update. A-AC-26 also needs the audit-log fix in `src/opening_store.py`, planned in A02). **A03-MSR: PASS at unit level, accepted at 22:51, see the eighth update.** A-009 stays OPEN: mitigated within the approved scope, not removed.
- PR #10 (`.gitignore` rules only) was merged by the repository owner's account. Before that it was frozen by PM instruction. The PM lifted the freeze at 22:51, see the eighth update.
- `main` is still unprotected (checked 2026-12-22 22:22 +07:00). The account that opened PR #15 to #18 also merged them, without a review on GitHub. So the rule that a person other than the author merges is not shown to be met [CẦN PM XÁC NHẬN].

**Eighth update 2026-12-22 (documentation only).** PM decision received 22:51 +07:00 (record: `PM_DECISION_RECORD_START_B01_B05_2026-12-22.md`, external archive):
- **B01 and B05 are started.** Their PD-02 authorisations are in effect, for the files and changes in section 6 of the approval package. A02, I01b, B03-FC, B04-FC, I02, I03 and I04 were not started at that time.
- The scope of A01 is extended by two files: `tests/test_ai_pipeline_privacy.py` for T-FC-06, and the protected file `predict.py` for T-LS-07 only.
- **A03-MSR is ACCEPTED at unit level** (PR #18, `5aa7356`). A-009 stays OPEN: mitigated, not removed.
- The merge of PR #10 was intended. Its freeze is lifted.
- Work done after this decision, in pull requests that were open at that time (merged later, see the ninth update), not accepted: PR #20 (B01), PR #21 (B05), PR #22 (A01, T-FC-06 and T-LS-07). Evidence is at unit level, on synthetic data; Fabric tests are NOT RUN. A01 stays INCOMPLETE, because A-AC-26 also needs the audit-log fix in `src/opening_store.py`, planned in A02.
- B01 must not reach any channel without B03-FC.

**Ninth update 2026-12-22 (documentation only).** PM decision received 23:22 +07:00 (record: `PM_DECISION_RECORD_CSV_NO_OVERWRITE_2026-12-22.md`, external archive), and the state of `main` at `d5a2bee`:
- **`predict.py --csv` must refuse an existing target** with a clear error and keep the old file. `tests/test_verdict_separation.py` is added to the A01 scope for this behaviour. Implemented in PR #23: not accepted, and not merged at that time (merged later, see the tenth update).
- PR #19 to #22 are merged. **B01, B05 and the rest of A01 are on `main`, not accepted at that time.** On `d5a2bee`: 187 Python tests OK, both Go packages OK. A-AC-06: PASS at unit level, on synthetic data; it finds declared duplicates only, not rescans or a false hash. A-AC-07: INCOMPLETE. All its listed tests pass at unit level, but it also requires that supersede and batch closing are disabled, which needs B03-FC. Fabric tests are NOT RUN. No finding is closed.
- **`main` had to stay off every channel until B03-FC was merged** (merged later in PR #25): `ProposeSupersedeExpectedSet` still ignored `refowner` (B-026).
- `main` is still unprotected (checked 2026-12-22 23:23 +07:00). One account opened and merged PR #19 to #22, without a review on GitHub [CẦN PM XÁC NHẬN].

**Tenth update 2026-12-23 (documentation only).** PM instruction received 00:07 +07:00 (record: `PM_DECISION_RECORD_START_B03-FC_2026-12-23.md`, external archive), and the state of `main` at `a07ac85`:
- **B03-FC is started.** Its PD-02 authorisation is in effect, for the first statement of `CommitBatch`, `AttestEmptySet` and `ProposeSupersedeExpectedSet` in `main.go`, and for `main_test.go`. A02, I01b, B04-FC, I02, I03 and I04 were not started at that time.
- Implemented in PR #25 (`cfc3280` at that time): not merged and not accepted at that time (see the twelfth update). The three functions always return `DISABLED_PENDING_B03_Q04`, so no batch can be closed. Until PR #25 was merged, they were enabled on `main`. The chaincode on `a07ac85` is identical to `d5a2bee`.
- On `cfc3280`, at unit level: the chaincode behaviour of A-AC-23 passes, and A-AC-07 passes. A-AC-23 as a whole was INCOMPLETE at that time: the release documentation had to say that a lock is not an approval of a final set (text added later in PR #25; the criterion is not closed until it is confirmed on `main`, see the eleventh update). T-DCF-09 is NOT RUN.
- B-006, B-007 and B-026 stay OPEN until B03. The control exists in the chaincode only; Q-04 is not claimed at deployment level.
- PR #23 and #24 are merged. `predict.py` on `main` refuses an existing `--csv` target. 189 Python tests OK, both Go packages OK.
- Open for the PM at that time: two error texts in `main.go` and two README files still described the disabled functions as usable (decided at 00:34, see the eleventh update).

**Eleventh update 2026-12-23 (documentation only).** PM decision received 00:34 +07:00 (record: `PM_DECISION_RECORD_B03-FC_TEXT_AND_ACCEPTANCE_2026-12-23.md`, external archive):
- The two error texts about `AttestEmptySet` in `main.go` and the two README files may be corrected. This is done in PR #25 (`ca23ba5`), which was not merged at that time. The README of the ledger module now says that a lock is not an approval. **A-AC-23 and A-AC-07: PASS at unit level on `ca23ba5`**, with CI on that commit. T-DCF-09 is NOT RUN (accepted by the PM for the MSR, C-4).
- **B05, B01 and B03-FC were not accepted at that time.** The PM decided after PR #25 was merged and A-AC-07 and A-AC-23 were confirmed on `main` (twelfth update).
- **B04-FC was not started at that time.** Only its preparation was allowed (started later, see the twelfth update).
- **A02 stays blocked** until the legal conclusion on PD-05 `[Legal confirmation needed]`.
- Branch protection (replaced on 2026-12-23, see the twelfth update): a repository admin was to switch it on at once: require a pull request with at least one approval by someone other than the author and the checks `unit-tests` and `chaincode-tests`, and to block direct pushes. `main` was still unprotected when it was last checked (2026-12-23 00:35 +07:00).

**Twelfth update 2026-12-23 (documentation only).** PM decisions received 02:27 and 13:06 +07:00 (records: `PM_DECISION_RECORD_START_B04-FC_2026-12-23.md`, `PM_DECISION_RECORD_ACCEPT_B05_B01_B03-FC_START_I01b_2026-12-23.md`, external archive), and the state of `main` at `718e4bd`:
- **B05, B01 and B03-FC are ACCEPTED at unit level, on synthetic data,** on `main` `ee540ba` (13:06). A-AC-07 and A-AC-23 PASS there. T-DCF-09 is NOT RUN (accepted by the PM, C-4). This does not accept Fabric behaviour, deployment or real ballots.
- PR #25, #26 and #27 are merged. On `main`, `CommitBatch`, `AttestEmptySet` and `ProposeSupersedeExpectedSet` always return `DISABLED_PENDING_B03_Q04`; no batch can be closed. The control exists in the chaincode only: Q-04 is not claimed at deployment level, and B-006, B-007 and B-026 stay OPEN until B03.
- **B04-FC is started** (02:27); PD-02 is in effect for it, for `main_test.go`. Its tests are on `main` (PR #27), not accepted at that time. The release text on Q-06 and PD-31 in `modules/blockchain-ledger/README.md` (allowed at 13:06) is in PR #29 (`1c0b9d2`), because PR #27 was merged before the text could be added. The PM had asked for the text in PR #27 itself; the separate pull request needed the PM's confirmation (given later, see the thirteenth update). Until that pull request was merged, A-AC-24 was INCOMPLETE on `main`. T-ACF-07, 10 and 11 are NOT RUN (C-4).
- **I01b is started** (13:06), for the new file `contract_test.go` only. Implemented in PR #28 (`69a1ae8`): not merged and not accepted at that time. A-AC-19 as a whole is INCOMPLETE: no test checks an artifact of a real pipeline run (A02), and the place of the provenance field is undecided.
- `docs/stride.md` line 11 (allowed at 13:06) is corrected in PR #30 (`66af2b9`): not merged at that time.
- **Branch protection is not switched on** (02:27, confirmed at 13:06). This replaces the decisions of 2026-12-22 20:38 and 2026-12-23 00:34. The rules "one pull request per WP" and "no direct push" are kept by process and mandatory review; GitHub does not enforce them. PR #25 to #27 were opened and merged by one account, without a review on GitHub; the independent reviews were made by AI agents (external archive). So the rule that a person other than the author reviews and merges is not shown to be met for PR #25 to #27 [CẦN PM XÁC NHẬN]. The one-account decision of 13:26 (thirteenth update) covers PR #28 to #31 and later pull requests; it does not name PR #25 to #27.
- **A02 and I02 stay blocked** until the legal conclusion on PD-05 `[Legal confirmation needed]`. The PD-31 limit stays: channel members can read raw client IDs in blocks.
- Merging does not permit deployment. That needs its own PM instruction and a fresh channel; Fabric tests are NOT RUN.

**Thirteenth update 2026-12-23 (documentation only).** PM decisions received 13:22, 13:26 and 13:27 +07:00 (records: `PM_DECISION_RECORD_PR28-31_B04-FC_I01b_2026-12-23.md`, `PM_DECISION_RECORD_ACCEPT_B04-FC_I01b_PD-05a_2026-12-23.md`, external archive), and the state of `main` at `17dbe63`:
- **B04-FC and I01b are ACCEPTED at unit level, on synthetic data,** on `main` `17dbe63` (13:26). PR #28 to #31 are merged and the tests passed again on that commit: 189 Python tests OK, both Go packages OK, CI green. A-AC-24: PASS at unit level; T-ACF-07, 10 and 11 stay NOT RUN (C-4). A-AC-19 as a whole stays INCOMPLETE: it needs an artifact of a real pipeline run (A02) and a decision on the place of the provenance field. This does not accept Fabric behaviour, deployment or real ballots.
- **PR #29 instead of PR #27** for the B04-FC text: agreed (13:22).
- **One GitHub account** (`Shoun93`) may open and merge pull requests in this phase (13:26). The PM also accepts this for PR #28 to #31, which did not meet the 13:22 instruction. The independent technical review stays mandatory, and its result is written in the pull request or the WP report before the merge. GitHub does not enforce a separation of accounts.
- **Risk recorded (13:22):** a client that sends `RecordBallot` to a peer of Org1 for endorsement can show that peer the salt, the label, the confidence and the image hash. The client must choose the right peers; the chaincode cannot enforce it.
- **PD-05: the PM chose option (a)** (13:27): accept the identity fields on the template for synthetic data only, document this as a limit, forbid real ballots of this form. **The legal confirmation is not received** `[Legal confirmation needed]`, so A-006 stays OPEN and **A02 and I02 stay blocked.** Neither has a start instruction.
- A01 stays INCOMPLETE until the audit-log fix in `src/opening_store.py` (A02). Real Fabric and the real pipeline are NOT RUN. No finding is closed.

**Notice, 2026-12-22:** PR #13 merged code labelled I01a, A01, A02 and an opening store to `main` (`844e22d`, 19:31 +07:00). It changes the protected files `main.py` and `src/secrets_store.py`. No G2 approval, PD-02 authorisation, PD-05 legal confirmation or start instruction for it is recorded in these documents. The merge is not an acceptance. **PM decision received 2026-12-22 20:38 +07:00: option K.** The code stays on `main` as NOT ACCEPTED and is corrected through each WP. This is not a retroactive approval.

The assessments of 20 Dec are kept and marked "was …". Criterion IDs G1-1…G1-5 and G2-1…G2-6 follow `M02_master_workplan.md` §6. **Phase 1 implementation is NOT AUTHORISED by this decision.**

Independent review is recommended assurance only. It is not a mandatory G1 criterion or blocker.

Five levels are kept apart: planning readiness (G1), G2 implementation-authorisation readiness, per-WP implementation authorisation, technical verification, and release readiness.

Four levels as assessed on 20 Dec (later changes are marked):

| Level | Meaning | Current state |
|---|---|---|
| Planning completeness | Every decision, dependency, AC and test is identified and consistent | Complete as far as structural checks show (`build.py`/`validate.py` exit 0). Agent D final verdict: **PASS WITH CONDITIONS** (`AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc4.md`); the earlier rc2 report `AGENT_D_FINAL_DELTA_RECHECK.md` recorded FAIL (historical) |
| Design approval (G1) | PM accepts the plan and the MSR boundaries | **APPROVED WITH CONDITIONS** (PD-03 Option C; 2026-12-21/22) — was "Not approved" (20 Dec) |
| Implementation authorisation (G2 + PD-02 + separate PM instruction) | PM authorises named WPs on named files | G2 approved (2026-12-22 21:00). PD-02 takes effect per WP with its start instruction. Started on 2026-12-22: I01a, A01, A03-MSR (21:16), B01, B05 (22:51); on 2026-12-23: B03-FC (00:07), B04-FC (02:27), I01b (13:06). No other WP may start |
| Deployment readiness | Release gates PASS with executed evidence | Not assessable. As of 20 Dec: no implementation existed. Since `844e22d` (PR #13), `main` holds code labelled I01a, A01 and A02 and an opening store; that code was not accepted. I01a was accepted later at unit/contract scope only (PR #16), and at unit level only: A03-MSR (PR #18), B05, B01 and B03-FC (PR #21, #20, #25), B04-FC (PR #27, #29), I01b (PR #28). Q-04 is not claimed at deployment level |

## G1 — Planning readiness

Criteria are from `M02_master_workplan.md` §6.

| # | Dependency / criterion | Evidence | Status | Blocking effect | Closure action | Owner |
|---|---|---|---|---|---|---|
| 1 (G1-1) | All material PM decisions identified | `FINAL_OPEN_DECISION_REGISTER.md`; PM brief Tiers 1–3 | Met [Verified — document review]; **formally approved by the PM as part of G1** (2026-12-21/22) | none | — | PM |
| 2a | PD-23 release scope | PM instruction 20 Dec 2026 | **APPROVED** (B′) | none | — | PM |
| 2b | PD-30 Q-04 boundary | PM instruction 20 Dec 2026 | **APPROVED** (b) | none | — | PM |
| 2c (G1-2) | PD-03 salt custody / Q-11 (MSR boundary: B07 in or out) | PM decision: PD-03 = **Option C** (PM written instruction received 2026-12-21 19:13 +07:00; exact Q-12 definition and documentation scope confirmed in the PM instruction received 2026-12-22 00:53 +07:00) | **RESOLVED WITH CONDITIONS** — was OPEN (20 Dec). Salt stays hex in PDC (`main.go:283`, `:302` at `d5a2bee`); L-001 unresolved residual risk; selecting Option C does not prove Q-11 compliance, which remains unresolved (PM instruction received 2026-12-22 17:51 +07:00) [CẦN PM XÁC NHẬN]; image filenames out of CSV: NOT IMPLEMENTED; fail-closed `BALLOT_SALT_KEY` and removal of the unsafe local fallback-key mechanism: Required before A01 acceptance — code merged to `main` in PR #13 (`844e22d`, 2026-12-22) without a PD-02 authorisation; NOT ACCEPTED. The later conditional PD-02 grant is not retroactive. Research and synthetic data only in Phase 1. No real election images or data before legal confirmation under Q-12 (`[LEGAL CONFIRMATION REQUIRED] — Cấm sử dụng ảnh/dữ liệu bầu cử thật trước khi có kết luận pháp lý; toàn bộ kiểm thử hiện tại chỉ chạy trên dữ liệu giả lập.`) and the salt-custody upgrade to an external secret manager/KMS or custody separation | none for G1 | Conditions carried into A01/A02 and into any real-data decision. Historical closure action (20 Dec): "PM selects A/B/C and records the Q-11 interpretation"; no verified record of a Q-11 interpretation exists | PM |
| 3 (G1-3) | Every MSR WP has ACs | `M01_acceptance_criteria.md`; validator R6.x | Met [Verified — structural] | none | — | — |
| 4 (G1-4) | Critical dependencies identified | `M01_dependency_matrix.csv`; §3a needed-by table | Met [Verified — structural] | none | — | — |
| 5 (G1-5) | Security and privacy invariants preserved | No flag change, no ballot–voter linkage, no history rewrite; PD-30(b) recorded as a fail-closed remediation (B03-FC: on `main` since PR #25 (read at `718e4bd`), `CommitBatch`, `AttestEmptySet` and `ProposeSupersedeExpectedSet` return `DISABLED_PENDING_B03_Q04` as their first statement); T-LBL-03 split weakens nothing | **Accepted at planning level only** (PM, G1) — was "Met for the planning documents" (20 Dec). L-001 is retained as an unresolved residual risk. Code security is **not** verified; B-002 and B-026 remain open. Agent D confirmation: see delta re-check | none | — | PM |
| 6 (assurance) | Agent D independent confirmation of F-01..F-04 | `AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc4.md` (final); `AGENT_D_FINAL_DELTA_RECHECK.md` (rc2, FAIL — historical) | **PASS WITH CONDITIONS** (rc4 addendum) | None for G1: independent review is recommended assurance only, not a mandatory G1 criterion or blocker (PM, 2026-12-21/22) — was treated as a G1 blocker on FAIL (20 Dec, superseded) | Correct findings; re-check | Agent D / author |

**G1 status (PM decision, PM written instruction received 2026-12-21 19:13 +07:00; exact Q-12 definition and documentation scope confirmed in the PM instruction received 2026-12-22 00:53 +07:00): APPROVED WITH CONDITIONS** under PD-03 Option C. G1-2 is RESOLVED WITH CONDITIONS. This is planning readiness only. It is not a technical security certification, a G2 approval, implementation authorisation or release approval. Row 6 and any other independent review are recommended assurance, not mandatory G1 criteria.

*Historical verdict (20 Dec 2026, superseded by the PM decision above):* **G1 verdict: NOT APPROVED.** Mandatory dependency PD-03 is unresolved. Under the rule "no unconditional approval while a mandatory dependency is unresolved", G1 cannot be APPROVED. APPROVED WITH CONDITIONS is also not appropriate, because PD-03 changes the MSR boundary itself (B07 in or out; under A/B, B′ is missed). It is a precondition, not a condition that can follow approval.

*Historical analysis (20 Dec 2026, superseded by the PM decision above; not a current G1 criterion or condition):* What turns G1 into a decision the PM can approve: a PD-03 decision recorded in writing (and, if Agent D reports a FAIL, those findings corrected and re-checked).

## G2 — Implementation authorisation readiness

| # | Dependency / criterion | Evidence | Status | Blocking effect | Closure action | Owner |
|---|---|---|---|---|---|---|
| 1 (G2-1) | MSR test definitions complete | `M01_MSR_test_specifications.md` (0 MSR pending; T-LBL-03a in, T-LBL-03b out) | **MET** (PM 2026-12-22 20:38) — was Met (20 Dec), then NEEDS PM CONFIRMATION. Decisions of 2026-12-22 added or changed MSR tests: T-FC-08, T-MOD-01 to 03, T-IMG-02, T-DUP-05, T-MRK-01 and tests for DN-AC-1 to 4. The PM approved the definitions (`MSR_TEST_SPEC_ADDENDUM_2026-12-22.md`, revision 2, external archive). All were NOT RUN when approved; later unit-level results are in `wp-reports/` | none for G2 | Closed. Correction E-2 for T-LS-05 (`MSR_TEST_SPEC_ERRATUM_2026-12-22.md`, external archive) approved (2026-12-22 20:53) | PM |
| 2 (G2-6) | PD-02 per-WP written authorisation | `M02_master_workplan.md` §5: every mapped row "not granted" (rows with no mapped WP show "—") | **GRANTED CONDITIONALLY** (PM 2026-12-22 20:38), one per WP; **in effect for A01 and A03-MSR** (started 2026-12-22 21:16) **and for B01 and B05** (started 22:51) **and for B03-FC and B04-FC** (started 2026-12-23 00:07 and 02:27); not in effect for the others until their start instructions exist — was OPEN. I01 exception (PM Option B, 2026-12-21/22): zero protected files, no separate protected-file authorisation needed; this is not implementation authorisation | none for G2. No protected file may change before the grant takes effect | Start instruction per WP after G2. Covered: A01 incl. two lines of `config.yaml` and, since 2026-12-22 22:51, `predict.py` for T-LS-07 only, A02, A03-MSR, B01, B03-FC, B04-FC, B05. `merkle/merkle.go` is not covered (PD-14) | PM |
| 3 (G2-5) | PD-04 salt key source | PM decision record | **DECIDED — (a)** (PM 2026-12-22) — was OPEN (20 Dec) | none for G2 | Closed. The path values are approved (PM 2026-12-22 20:53); A01 applies them (started 2026-12-22 21:16) | Member 2 |
| 4 (G2-5) | PD-06 commitment contents | PM decision record | **DECIDED — (a)** (PM 2026-12-22) — was OPEN (20 Dec) | none for G2 | — | — |
| 5 (G2-5) | PD-07 predict.py output; A-009 handling | PM decision record | **DECIDED — (a)** (PM 2026-12-22) — was OPEN (20 Dec). A-009 = option (ii), fix inside A03, +0.5 person-day. Operator attestation on old run directories: **WAIVED** (PM 2026-12-22 21:00), not received | none for G2 (waived). Was "Mandatory for G2 (G2-5) and for A03". The PM extended the waiver to the start of A03-MSR (2026-12-22 21:16) | None. If an old run directory exists, A-001 is P0. A03 was merged on 2026-12-22 (PR #18), so the rule to disable `predict.py` now applies only to copies from before that merge | PM + operator |
| 6 (G2-5) | PD-10 duplicate key | PM decision record | **DECIDED — (a)**, synthetic data only (PM 2026-12-22) — was OPEN (20 Dec) | none for G2 | — | — |
| 7 (G2-5) | PD-11 migration / set semantics | PM decision record | **DECIDED — (a)** (PM 2026-12-22) — was OPEN (20 Dec). Refs not carried over on supersede are released, in B03 | none for G2 | — | — |
| 8 (G2-5) | PD-14 hex case | PM decision record | **DECIDED — (a)**, in `requireHex`; `merkle.go` unchanged (PM 2026-12-22) — was OPEN (20 Dec) | none for G2 | — | — |
| 9 (G2-4) | PD-30(b) boundary | PM approval; A-AC-23 | **APPROVED** as a planning decision. **Merged (PR #25) and accepted at unit level (2026-12-23 13:06):** on `main` since PR #25 (read at `718e4bd`), `CommitBatch`, `AttestEmptySet` and `ProposeSupersedeExpectedSet` return `DISABLED_PENDING_B03_Q04` as their first statement; the boundary holds at chaincode level only | none for G2 as a planning gate; B03-FC was started on 2026-12-23 00:07. Deployment-level Q-04 NOT VERIFIABLE | Keep B-026 open until B03; do not claim Q-04 at deployment level | PM |
| 10 (start gate) | PD-31 Q-06 | PM brief; needed by 8 Jan (old B′ model, historical) | **DECIDED — (a)** (PM 2026-12-22 20:38) — was OPEN | **Not a G2 prerequisite**. B04-FC was started on 2026-12-23 02:27. Was "Mandatory for B04-FC; G2 on 21 Dec presupposes it by 8 Jan" | — | — |
| 11 (G2-6) | Capacity / schedule approval | PD-23 = B′ approved; plan K approved and Members 1 to 3 named (PM 2026-12-22 20:38). Was: Member 1 reallocation `[Assumption: PM confirms in PD-23]` | **MET** (Lead named, PM 2026-12-22 20:53) — was PARTLY MET. Plan K, most likely scenario (RC = T0 + 14 working days), Members 1 to 3 and FTE 0.7 decided (PM 2026-12-22 20:38). The Lead is Member 2; the schedule was not recalculated for this choice. Plan K leaves 18.0 pd of work `[Assumption]`. Earlier effort basis: MSR 19.75 pd, Member 1 7.00 pd; the A02 additions are estimated at +0.5 pd `[Assumption]`, which gives 20.25 pd if I01a, A01 and A02 are done in full | none for G2. The 22 Dec start milestone is **MISSED** under the old B′ model (PM instruction received 2026-12-22 17:51 +07:00) | Closed. Historical closure action (20 Dec): "PM confirms allocation, 0.7 FTE, start 22 Dec" | PM |
| 12 (G2-5) | Ledger design note approval (**before the G2 request**; was "before B01") | §3a: needed by 24 Dec (expected; old B′ model, historical); PM instruction received 2026-12-22 18:52 +07:00 | **APPROVED** (PM 2026-12-22 19:31 +07:00): `LEDGER_DESIGN_NOTE_B01_DRAFT_2026-12-22.md`, revision 3 (external archive) — was OPEN. Historical timing (20 Dec): "Member 1 day 1" | Closed for G2. B01 and B03-FC must reach any channel together | — | — |
| 13 (start gate) | PD-05 `[Legal confirmation needed]` | PM brief; needed by 30 Dec (old B′ model, historical) | **PM: option (a)** (2026-12-23 13:27). **LEGAL CONFIRMATION REQUIRED**, not received | **Not a G2 prerequisite** (Conditional G2 option B, 2026-12-21/22). **A02 must not start** without PD-05 legal confirmation. Was "Mandatory for A02" | Legal confirmation before A02 starts | PM + legal |
| 14 (open question) | Legal basis for opening commitments `[Legal confirmation needed]` | `M01_commitment_opening_store.md` | **LEGAL CONFIRMATION REQUIRED** | Any real opening is blocked; G2 effect on A02 [CẦN PM XÁC NHẬN]. An implementation was merged in PR #13 (`844e22d`) before this question was answered | Legal confirmation, or restrict to synthetic data | Legal + PM |
| 15 (G2-3, G2-4) | Each WP has exact proposed paths; deferred workflows have **planned** controls | Task packs (A03 MSR/STRETCH paths split); B03-FC (on `main`, accepted at unit level), B04-FC (on `main`, accepted at unit level), A02-X (planned, **not implemented**) | Met for the planning documents only [Verified — structural] | none | — | — |
| 16 (G2-pre) | G1 | above | **APPROVED WITH CONDITIONS** (2026-12-21/22) — was NOT APPROVED (20 Dec) | Satisfied as a prerequisite; G1's conditions carry into A01/A02 | — | PM |

**G2 status: APPROVED** (PM decision received 2026-12-22 21:00 +07:00). Was NOT APPROVED. No check for old run directories or fallback key files on operator machines is recorded. If an old run directory is found, A-001 becomes P0. A03 was merged on 2026-12-22 (PR #18), so the rule to disable `predict.py` now applies only to copies from before that merge.
- G2-2 (protected-file mapping ready for PM authorisation) has no row above. `M02_master_workplan.md` §6 records it as "(2) yes (§5)". That is the package's own readiness statement, not a PM authorisation. The conditional authorisation is recorded under G2-6 (row 2).
- G2-5 is closed: the operator attestation on old run directories (PD-07) was waived by the PM, not received. PD-04, PD-06, PD-07, PD-10, PD-11, PD-14 and the ledger design note are decided (2026-12-22).
- G2-1 is met (row 1).
- G2-6 is met (row 11). The Lead, the schedule, the member allocation, FTE and PD-02 are decided.
- PD-05 and PD-31 are no longer G2 prerequisites (Conditional G2 option B). PD-05 gates the start of A02. PD-31, which gated B04-FC, is decided.
- G2 does not start the MSR WPs as a group; each WP still needs its own written start instruction.

*Historical verdict (20 Dec 2026, partly superseded: PD-05 and PD-31 are no longer in the G2 set, and G1 is approved):* **G2 verdict: NOT APPROVED.** The G2 open set is the same as in the package (executive summary and workplan G2 row, build rc4): PD-02 per-WP written authorisation, PD-04, PD-05 `[Legal confirmation needed]`, PD-06, PD-07, PD-10, PD-11, PD-14, PD-31, the ledger design-note approval and PM confirmation of the B′ staffing assumptions. G1 is also outstanding. Item 14 (legal basis for opening commitments) is outside this set; its G2 effect is [CẦN PM XÁC NHẬN].

Even after every item above is closed and the PM approves G2, implementation still needs a separate, explicit PM instruction per WP. Committing, pushing, opening PRs, merging and deployment each need their own instruction.

## Schedule effect (B′)
**The 22 Dec start milestone is MISSED under the old B′ model** (PM instruction received 2026-12-22 17:51 +07:00). By that model, B′ (RC by 18 Jan, PM acceptance 19 Jan) can no longer be met. The PM approved plan K on 2026-12-22 at 20:38 +07:00 (RC = T0 + 14 working days, most likely scenario; T0 = 2026-12-22 since the start instructions of 21:16). The earlier proposal is `B_PRIME_SCHEDULE_PROPOSAL_2026-12-22.md` (external archive).

*Historical planning model of 20 Dec 2026, kept unchanged:*

- If all start-of-work decisions (G1, G2, PD-02, PD-03, PD-04, PD-06, PD-07, PD-10, PD-11, PD-14) are recorded by the end of Mon 21 Dec: expected RC 18 Jan 2027, PM acceptance 19 Jan, buffer 0.93 working days. These are planning estimates.
- Decisions on 22 Dec (offset 2): RC day 19.07 (19 Jan) — B′ missed.
- PD-03 = A or B: B07 ≥ 2.0 pd — B′ missed.
- PD-30 = (a) would have missed B′; (b) is approved, so this risk is closed.
