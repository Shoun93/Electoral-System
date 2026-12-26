# Final open-decision register (Workstream C)

Package: Electoral-System M00–M02 v2.3.2. Recorded: **Sun 2026-12-20 17:35 +07:00** (Asia/Ho_Chi_Minh).
Historical deadline for start-of-work decisions under B′: **end of Mon 21 Dec 2026**. At the time of recording this deadline **has not passed**. Nothing here is backdated. (As of 2026-12-22 the deadline has passed and the 22 Dec start milestone is MISSED under the old B′ model. A replacement schedule was approved on 2026-12-22 at 20:38 +07:00; see the third update.)

Sources:
- PM approvals: PM instruction received 20 Dec 2026 (§6 "Already approved decisions"; no approval date stated) (`evidence/PM_instruction_2026-12-20_final_closure.txt`, SHA-256 in `EVIDENCE_INDEX.md`).
- Everything else: package v2.3.2 (`PM_DECISION_BRIEF.md`, `M01_open_decisions.md`, `M02_capacity_calculation.md` §3a, `M02_master_workplan.md` §5–§6).

Rule applied: a recommendation is not an approval. A status is **APPROVED** only when the PM instruction says so in writing. No approval was inferred.

**Update 2026-12-22 (documentation only).** This update records later PM decisions (PM written instruction received 2026-12-21 19:13 +07:00; exact Q-12 definition and documentation scope confirmed in the PM instruction received 2026-12-22 00:53 +07:00):
- PD-03 = Option C, with conditions.
- G1 = APPROVED WITH CONDITIONS.
- Conditional G2 option B: PD-05 and PD-31 become WP start gates.
- PD-02: I01 exception.
- Q-11: compliance remains unresolved. Selecting Option C does not prove it (PM instruction received 2026-12-22 17:51 +07:00).
- Schedule: the 22 Dec start milestone is MISSED under the old B′ model (PM instruction received 2026-12-22 17:51 +07:00).

**Second update 2026-12-22 (documentation only).** PM decisions received 2026-12-22 19:31, 20:08 and 20:10 +07:00 (record: `PM_DECISION_RECORD_DESIGN_NOTE_B01_2026-12-22.md`, external archive; see `EVIDENCE_INDEX.md`):
- Ledger design note B01, revision 3: APPROVED as design baseline.
- PD-04, PD-06, PD-07, PD-10, PD-11 and PD-14 = option (a), each with the details in its section below.
- A-009: minimal fix inside A03, +0.5 person-day.
- Open for G2 at that time: the operator attestation (PD-07), confirmation of the new test definitions (G2-1), PD-02, staffing and schedule.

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
- A02 was blocked until legal confirmation of PD-05 `[Legal confirmation needed]`. No start instruction was given at that time.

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
- **I01a is ACCEPTED FOR UNIT/CONTRACT SCOPE:** only the `fabric_batch.json` data contract (PR #16), checked on synthetic data. The real pipeline and a real Fabric network are not verified, and this is not end-to-end evidence. Current pipeline order compliance: NOT VERIFIED. Actual producer-side order verification: DEFERRED TO WP A02 (as of 2026-12-22; A02 later tested the order on the artifact of a fake run only).
- The dependency of B01 and B05 on I01a is satisfied. B01 and B05 were not started at that time: the PM kept the condition of a separate start instruction for each WP. They were started at 22:51, see the eighth update.
- PR #15 to #18 are merged. Merging is not acceptance. **A01: INCOMPLETE** (T-FC-06 and T-LS-07 NOT MET at that time. T-FC-06 needs `tests/test_ai_pipeline_privacy.py`; T-LS-07 needs the protected file `predict.py`, so PD-02 for A01 had to be extended; the PM extended it at 22:51, see the eighth update. A-AC-26 also needs the audit-log fix in `src/opening_store.py`, planned in A02). **A03-MSR: PASS at unit level, accepted at 22:51, see the eighth update.** A-009 stays OPEN: mitigated within the approved scope, not removed.
- PR #10 (`.gitignore` rules only) was merged by the repository owner's account. Before that it was frozen by PM instruction. The PM lifted the freeze at 22:51, see the eighth update.
- `main` is still unprotected (checked 2026-12-22 22:22 +07:00). The account that opened PR #15 to #18 also merged them, without a review on GitHub. So the rule that a person other than the author merges is not shown to be met [CẦN PM XÁC NHẬN].

**Eighth update 2026-12-22 (documentation only).** PM decision received 22:51 +07:00 (record: `PM_DECISION_RECORD_START_B01_B05_2026-12-22.md`, external archive):
- **B01 and B05 are started.** Their PD-02 authorisations are in effect, for the files and changes in section 6 of the approval package. A02, I01b, B03-FC, B04-FC, I02, I03 and I04 were not started at that time.
- The scope of A01 is extended by two files: `tests/test_ai_pipeline_privacy.py` for T-FC-06, and the protected file `predict.py` for T-LS-07 only.
- **A03-MSR is ACCEPTED at unit level** (PR #18, `5aa7356`). A-009 stays OPEN: mitigated, not removed.
- The merge of PR #10 was intended. Its freeze is lifted.
- Work done after this decision, in pull requests that were open at that time (merged later, see the ninth update), not accepted: PR #20 (B01), PR #21 (B05), PR #22 (A01, T-FC-06 and T-LS-07). Evidence is at unit level, on synthetic data; Fabric tests are NOT RUN. A01 was INCOMPLETE at that time, because A-AC-26 also needs the audit-log fix in `src/opening_store.py`, planned in A02.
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
- **A02 stayed blocked** until the legal conclusion on PD-05 `[Legal confirmation needed]` (started later on synthetic data only, see the fourteenth update).
- Branch protection (replaced on 2026-12-23, see the twelfth update): a repository admin was to switch it on at once: require a pull request with at least one approval by someone other than the author and the checks `unit-tests` and `chaincode-tests`, and to block direct pushes. `main` was still unprotected when it was last checked (2026-12-23 00:35 +07:00).

**Twelfth update 2026-12-23 (documentation only).** PM decisions received 02:27 and 13:06 +07:00 (records: `PM_DECISION_RECORD_START_B04-FC_2026-12-23.md`, `PM_DECISION_RECORD_ACCEPT_B05_B01_B03-FC_START_I01b_2026-12-23.md`, external archive), and the state of `main` at `718e4bd`:
- **B05, B01 and B03-FC are ACCEPTED at unit level, on synthetic data,** on `main` `ee540ba` (13:06). A-AC-07 and A-AC-23 PASS there. T-DCF-09 is NOT RUN (accepted by the PM, C-4). This does not accept Fabric behaviour, deployment or real ballots.
- PR #25, #26 and #27 are merged. On `main`, `CommitBatch`, `AttestEmptySet` and `ProposeSupersedeExpectedSet` always return `DISABLED_PENDING_B03_Q04`; no batch can be closed. The control exists in the chaincode only: Q-04 is not claimed at deployment level, and B-006, B-007 and B-026 stay OPEN until B03.
- **B04-FC is started** (02:27); PD-02 is in effect for it, for `main_test.go`. Its tests are on `main` (PR #27), not accepted at that time. The release text on Q-06 and PD-31 in `modules/blockchain-ledger/README.md` (allowed at 13:06) is in PR #29 (`1c0b9d2`), because PR #27 was merged before the text could be added. The PM had asked for the text in PR #27 itself; the separate pull request needed the PM's confirmation (given later, see the thirteenth update). Until that pull request was merged, A-AC-24 was INCOMPLETE on `main`. T-ACF-07, 10 and 11 are NOT RUN (C-4).
- **I01b is started** (13:06), for the new file `contract_test.go` only. Implemented in PR #28 (`69a1ae8`): not merged and not accepted at that time. A-AC-19 as a whole is INCOMPLETE: no test checks an artifact of a real pipeline run (A02), and the place of the provenance field is undecided.
- `docs/stride.md` line 11 (allowed at 13:06) is corrected in PR #30 (`66af2b9`): not merged at that time.
- **Branch protection is not switched on** (02:27, confirmed at 13:06). This replaces the decisions of 2026-12-22 20:38 and 2026-12-23 00:34. The rules "one pull request per WP" and "no direct push" are kept by process and mandatory review; GitHub does not enforce them. PR #25 to #27 were opened and merged by one account, without a review on GitHub; the independent reviews were made by AI agents (external archive). So the rule that a person other than the author reviews and merges is not shown to be met for PR #25 to #27. The PM accepted one account for PR #28 to #31 and later ones (thirteenth update), and for PR #25 to #27 (fourteenth update).
- **A02 and I02 were blocked** at that time, until the legal conclusion on PD-05 `[Legal confirmation needed]` (A02 started later, see the fourteenth update). The PD-31 limit stays: channel members can read raw client IDs in blocks.
- Merging does not permit deployment. That needs its own PM instruction and a fresh channel; Fabric tests are NOT RUN.

**Thirteenth update 2026-12-23 (documentation only).** PM decisions received 13:22, 13:26 and 13:27 +07:00 (records: `PM_DECISION_RECORD_PR28-31_B04-FC_I01b_2026-12-23.md`, `PM_DECISION_RECORD_ACCEPT_B04-FC_I01b_PD-05a_2026-12-23.md`, external archive), and the state of `main` at `17dbe63`:
- **B04-FC and I01b are ACCEPTED at unit level, on synthetic data,** on `main` `17dbe63` (13:26). PR #28 to #31 are merged and the tests passed again on that commit: 189 Python tests OK, both Go packages OK, CI green. A-AC-24: PASS at unit level; T-ACF-07, 10 and 11 stay NOT RUN (C-4). A-AC-19 as a whole stays INCOMPLETE: it needs an artifact of a real pipeline run (A02) and a decision on the place of the provenance field. This does not accept Fabric behaviour, deployment or real ballots.
- **PR #29 instead of PR #27** for the B04-FC text: agreed (13:22).
- **One GitHub account** (`Shoun93`) may open and merge pull requests in this phase (13:26). The PM also accepts this for PR #28 to #31, which did not meet the 13:22 instruction. The independent technical review stays mandatory, and its result is written in the pull request or the WP report before the merge. GitHub does not enforce a separation of accounts.
- **Risk recorded (13:22):** a client that sends `RecordBallot` to a peer of Org1 for endorsement can show that peer the salt, the label, the confidence and the image hash. The client must choose the right peers; the chaincode cannot enforce it.
- **PD-05: the PM chose option (a)** (13:27): accept the identity fields on the template for synthetic data only, document this as a limit, forbid real ballots of this form. **The legal confirmation is not received** `[Legal confirmation needed]`, so A-006 stays OPEN and **A02 and I02 were blocked** at that time. Neither had a start instruction (A02: see the fourteenth update).
- A01 was INCOMPLETE at that time, until the audit-log fix in `src/opening_store.py` (A02). Real Fabric and the real pipeline are NOT RUN. No finding is closed.

**Fourteenth update 2026-12-23 (documentation only).** PM decisions received 13:36 and 19:39 +07:00 (records: `PM_DECISION_RECORD_START_A02_SYNTHETIC_PD-09_2026-12-23.md`, `PM_DECISION_RECORD_ACCEPT_A02_A01_PD-09B_CONFIG_2026-12-23.md`, external archive), and the state of `main` at `25451b9`:
- **A02 was started on synthetic data only** (13:36). The PM lifted the start gate that the PM had set on A02. **No legal confirmation of PD-05 was received;** it stays required before any real ballot image or election data `[Legal confirmation needed]`. PD-02 is in effect for A02. A-006 stays OPEN.
- **A02 (A-AC-02, A-AC-27) and A01 (A-AC-26) are ACCEPTED with fake models and synthetic data** (test level by the WP report: integration), on `main` `25451b9` (19:39). PR #33 is merged and the tests passed again on that commit (T-XA-13 was not really tested, see the fifteenth update): 248 Python tests OK, both Go packages OK, CI green, the three authorisation flags `false`. T-XA-04 and T-XA-12 are NOT RUN (no threshold, PD-32). A-AC-19 as a whole stays INCOMPLETE: no artifact of a real pipeline run exists, and the place of the provenance field is undecided. This is not evidence of ballot secrecy, and it does not accept real models, Fabric behaviour, deployment or real ballots.
- **PD-09: option B** (19:39): the Git history is kept, with no rewrite and no force-push. The exposure is stated in the release notes (planned in I03; not written at that time, a draft exists since the sixteenth update; A-AC-18 is INCOMPLETE). The file names in `docs/audit/known_failures_wrong_mark.csv` are replaced by random numbers in PR #35. The old names, labels and predictions (synthetic data) stay readable in the public history, and the random numbers do not anonymise them. D-001 and D-002 stay OPEN.
- **`configs/config.yaml`:** the line `origin: SYNTHETIC_RESEARCH_ONLY` under `data` is allowed (19:39); it came in PR #34, merged later (20:41). Until then, `main.py` and `predict.py` on `main` refused to run. The line is a declaration; the program cannot recognise a real ballot.
- **Two A02 tests can fail by chance** (one failed on 2026-12-23 in the first CI run of PR #34): a log time with the seconds `20.6400` contains the fake confidence `0.6400`. No confidence value was written to the log. The fault can only cause a false failure, not a false PASS, and both tests passed in the acceptance run on `25451b9`. The correction changes one test file only and came in PR #36, merged later (20:41).
- **Training real models and OOF are NOT allowed** (19:39). The three authorisation flags stay `false`. A separate PM document is needed.
- **Key records** are kept in `BALLOT_SECRETS_DIR/keys/`, apart from the data files and outside the repository: agreed (19:39).
- **One GitHub account:** the exception also covers PR #25 to #27 (13:36). GitHub does not enforce a separation of accounts.
- **I02 was blocked** at that time by the decision of 13:26, because the decision of 13:36 names A02 only (started later, see the fifteenth update). I02, I03, I04 and A06 had no start instruction at that time. No finding is closed.

**Fifteenth update 2026-12-23 (documentation only).** PM decisions received 20:42 and 22:14 +07:00 (records: `PM_DECISION_RECORD_START_I02_SYNTHETIC_2026-12-23.md`, `PM_DECISION_RECORD_PREDICT_CONSOLE_OPTION_A_2026-12-23.md`, external archive), and the state of `main` at `2ba1c1a`:
- **Correction to the fourteenth update: T-XA-13 was not met when A02 was accepted.** `predict.py` printed which boxes were marked on each ballot, and no test ran `predict.py` for this rule. A-AC-02 was therefore INCOMPLETE on `25451b9`, although the WP report said PASS. Only synthetic data was used, and the shareable export never contained the list. I02 found the error. It is corrected in PR #38, merged at 22:08.
- **T-XA-13 now passes** with fake models and synthetic data on `main` `2ba1c1a`: 252 Python tests OK, both Go packages OK in CI, the three authorisation flags `false`. T-XA-04 and T-XA-12 stay NOT RUN. **A-AC-02 as a whole stays INCOMPLETE** for two more reasons: its point (8) requires the limits in the release notes (I03, not started at that time), and its point (6) forbids the label and the confidence of each ballot on the console, which `predict.py` still prints (option (a), see below). The acceptance of 19:39 rested on a wrong statement, so the PM was asked whether it stands for `2ba1c1a` with these open points (answered: it stands, see the sixteenth update).
- **I02 is started on synthetic data only** (20:42); the block of 13:26 ends. All I02 results must carry the label "đánh giá kỹ thuật trên dữ liệu giả lập". The PM confirms that tests use synthetic ballots only. This is not the legal confirmation of PD-05, which stays required before any real ballot `[Legal confirmation needed]`.
- **I02 result on `c0010c8`** (`main` `2ba1c1a` plus the evidence tool), in PR #39, not merged and not accepted at that time (see the sixteenth update): 130 tests, 121 PASS, 9 NOT RUN, 0 FAIL. The independent final check of `e87c900` is PASS. Not run: T-ACF-07, 10 and 11 and T-DCF-09 (Fabric), T-XA-04 and T-XA-12 (PD-32), T-DOC-01, T-DOC-02 and T-CI-01 (I03, A06, I04). T-SEC-08 passes on that commit. The local Go run used a replacement for `go.mod`. Some tests check less than their definition; the index states the known limits. **A-AC-20 is INCOMPLETE:** the run must be repeated on the release-candidate commit, which does not exist yet.
- **Console of `predict.py`: option (a)** (22:14). It still prints the technical label and the confidence of each ballot, and these lines can stay in a terminal log when a whole folder is run. It also prints a reason and the number of marked boxes; for 0 or 5 boxes this number gives the whole list. The PM text of 22:14 does not name these two items (accepted later, see the sixteenth update). This limit is accepted only for the technical evaluation on synthetic data. It is stated in the module README; the release notes follow in I03. **Before any real data** the PM requires a new review and option (b): totals only on the console, details only through `--csv`. Still required: no image file name, no valid or invalid conclusion, and the label "đánh giá kỹ thuật trên dữ liệu giả lập".
- PR #34 to #37 are merged (20:41). The PM message of 20:42 arrived without its item 1, so no PM text that approves these merges is recorded.
- A06, I03 and I04 had no start instruction at that time; they follow I02 (20:42). A-AC-02, A-AC-18 and A-AC-19 stay INCOMPLETE. No finding is closed.

**Sixteenth update 2026-12-23 (documentation only).** PM decision received 22:25 +07:00 (record: `PM_DECISION_RECORD_ACCEPT_I02_A02_CORRECTION_START_A06_I03_2026-12-23.md`, external archive), and the state of `main` at `48909f2`:
- **I02 is ACCEPTED on synthetic data.** PR #39 and #40 are merged (22:24). The PM approval of these merges was received at 22:25. The PM noted that the last commit of PR #40 (two wording corrections) was not reviewed again. After the merge, a new run on `main` `48909f2` gave the same 130 results: 121 PASS, 9 NOT RUN, 0 FAIL. A-AC-20 stays INCOMPLETE until the run on the release-candidate commit.
- **The acceptance of A02 stands** with fake models and synthetic data, on `main` `2ba1c1a`: T-XA-13 passes and A-AC-27 is unchanged. **A-AC-02 is INCOMPLETE** by decision of the PM: point (8), the limits are not in the release notes yet (waiting for I03); point (6), `predict.py` prints the result of each ballot (option (a)).
- **Console of `predict.py`:** the PM also accepts the reason and the number of marked boxes, only for the technical evaluation on synthetic data. With 0 or 5 marked boxes the number shows every marked position on the ballot. This does not meet point (6), does not replace the legal confirmation of PD-05, and option (b) stays mandatory before any real data.
- **A06 is started**, for the PD-09 decision record only, **then I03** (release notes, checksums, evidence index), on synthetic data only. I04 has no start instruction. The A06 record is in the external archive. The I03 draft is on the branch `docs/i03-release-notes`, not merged and not accepted.
- **Release-readiness rule** of the approved plan (`M02_master_workplan.md`, section 6): an open B-002, open A-003, A-004 or A-005, or a Q-04 or Q-06 control that is disabled but unproven prevents any release-readiness PASS. All of these are still open. The rule does not say when the PM must decide; a decision before I04 is recommended. Whether L-001 also blocks is open [CẦN PM XÁC NHẬN].
- I03 must not fill in a legal value for PD-32 `[Legal confirmation needed]` and must not sign the accepted-risk list of P1 findings for the PM. Both stay open.
- INCOMPLETE: A-AC-02, A-AC-18, A-AC-19, A-AC-20. NOT RUN: 9 tests. The three authorisation flags stay `false`. No finding is closed.

**Seventeenth update 2026-12-24 (documentation only).** PM instructions and decisions received 2026-12-24 07:51, 08:30 and 10:34 +07:00 (`evidence/PM_instruction_2026-12-24_0751_orchestrator.txt`, `PM_DECISION_RECORD_ANSWERS_DECISION_PACKAGE_2026-12-24.md`, `PM_DECISION_RECORD_POST_MERGE_LEDGER_INPUTS_2026-12-24.md`, external archive), and the state of `main` at `0ef20ed`:
- **07:51, orchestrator instruction:** one agent decides, plans and reviews, a second agent implements. Election rules, AI targets, legal questions, risk acceptance and G1/G2 stay reserved.
- **08:30, answers to the decision package:**
  - PD-02 is granted for `main.py` and `predict.py` only, for A04-R and then A05, one package at a time.
  - The B02/B03 and B04 design notes are **not approved** and no ledger code is authorised. A corrected, independently reviewed revision is required first. Close operations stay disabled.
  - Design inputs decided: questions 3.1, 3.3, 3.6, 3.7, 3.8, 3.10 and 3.11, each option (a). They do not approve a note. 3.2, 3.4, 3.5 (certificate mapping; proposed role name `model_registrar`) and 3.9 were left pending.
  - PD-13 = (b): the documents state which failed calls the ledger does not record.
  - WP-06A is authorised for the implementing agent, after file scope, acceptance criteria and review plan are given. The question named the Dockerfiles and the CI workflow; `go.mod` and `go.sum` stay closed.
  - No Fabric host: G4 stays NOT RUN.
  - Phase 1 is **not** declared or published as release-ready while mandatory P0/P1 and legal or security gates are open. A research snapshot may be considered only if marked not release-ready.
  - PD-01 B-Defer confirmed: Deliverable B is outside the present acceptance scope until the original BA document is supplied and the PM reopens it. C-001 and C-002 are deferred, not closed.
  - PD-03 = C confirmed for synthetic and research use in Phase 1 only; L-001 stays as a residual privacy risk. No real election data is authorised. The answer does not say whether Q-11 is met.
  - The A06 record (PD-09 = B) is confirmed.
- **Technical decisions of the orchestrator** (not PM decisions): OD-1 gate the non-OOF training functions; OD-2 third flag in the library gate; OD-3 refuse missing groups in `oof_mark_probs`; OD-4 replace the old example in `deploy.sh`; OD-5 keep the C4.5 variant and describe the differences; OD-6 no confidence for R03; OD-7 split A04-R and A05; OD-8 an unresolved legal label is not approved; OD-9 hash chain for the two registries; OD-10 test R10 on a synthetic page; OD-11 rule results without a ballot identifier; OD-12 register the Test read before loading; OD-13 lock file with one open point; OD-14 C4.5 model as JSON; OD-15 anchor the registries in the run manifest; OD-16 drift check on out-of-fold accuracy.
- **Merged on 2026-12-24** (merge commit; head commit of the package): #41 `f07c822` (sixteenth update); #42 `9fdaed1` (I03 draft; no PM acceptance of I03 is recorded); #43 `92b18d4`; #44 `4c244db` (DOC-1, `9b4c7ca`); #46 `cdd25c8` (A05-L, `b553bfe`); #47 `a31ac0e` (A04-R1, `0bec281`); #45 `6ea254f` (A04-G, `4a03a39`); #48 `1dcb435` (A04-R2, `2bb2087`); #49 `826015e` (A04-R3, `7df9335`); #50 `a91ff8f` (WP-06A, `7672e5e`); #51 `0ef20ed` (A05-P, `8d4b03a`). DOC-1, A04-G, A04-R1, A04-R2 and A05-L touch no protected file and were done under the 07:51 instruction; no separate per-package start instruction is recorded for them.
- **Mistaken push:** `Pic_interface.docx` was pushed directly to `main` (`e11a601`) by mistake and removed by #43. It stays readable in the Git history.
- **10:34, nine decisions:** (1) the merges of #49, #50 and #51 are accepted; (2) the direction of the two design notes is not formally approved for implementation; (3) `maxSet` = 100 and `maxBatch` = 20 references, constants for synthetic tests only, not benchmarked and not a production limit; (4) one counting unit may use several sets, if the division does not depend on labels or ballot content; (5) the sealed-test changes of question 3.12(a) are approved; (6) 3.13(a): a set cannot be replaced after its first batch, accepted for synthetic Phase 1 only; (7) 3.14: a set holds all ballots of one counting unit or a part that does not depend on labels, the supervisor takes count and root from a source outside the ledger, and the setID is opaque; the proposed format is `set_` plus 32 random lowercase hexadecimal characters, with no location, label or ballot content; (8) 3.15(a): T-AUD-04 is left out of Phase 1, no gateway; (9) no ledger code is authorised.
- **Four separate states.** *Merged:* all packages above. *CI passed:* run #122 on `0ef20ed` (Python and Go tests only). *Technically verified:* on a clean clone of `0ef20ed`, 319 Python tests OK and the I02 runner 121 PASS, 0 FAIL, 9 NOT RUN, with unit tests, fake models and synthetic data; WP-06A only in part (A-AC-16 INCOMPLETE). *Formally closed:* none. The PM has not accepted I03, DOC-1, A04, A05 or WP-06A as packages. A-AC-17 passed with fake models and must be repeated on the release candidate. A-AC-04 is INCOMPLETE: the unapproved 1 to 3 box rule is still hard-coded in `predict.py`, and T-LBL-13 has no test. A-AC-05 is INCOMPLETE: the gates pass at unit level, but some tests open the flags in memory and run the real `train_c45` and `train_baselines`, which the criterion does not allow. No test ran on real Fabric, a GPU or real data, and no container image was built.
- **Open:** approval of the two design notes; 3.2 (unique random `personId` from the certificate authority), 3.4 (closed list of supersede reason codes), 3.5 (MSP and attribute mapping of `model_registrar`); PD-02 for `main.go` and `main_test.go` (not granted); question 11 (Go version) and question 12 (`acceptance_feasible` in `metrics.json`); production values of `maxSet` and `maxBatch` (no benchmark); questions 3.16 to 3.20 on the ledger design, raised after 10:34 (form of the batch ID, custody of the list that ties a setID to its counting unit, further test changes in B02 including `contract_test.go`, the rule for dividing a unit, and the confirmation which of these B02 does not need).
- **Later on 2026-12-24, `main` `035ff6a`** (PR #52 merged at 14:03): CI run #125 green (`unit-tests`, `chaincode-tests`, `i02-evidence`); on a clean clone 319 Python tests OK, I02 runner 121 PASS, 0 FAIL, 9 NOT RUN, checksums valid. #52: merged, CI passed, verified at unit level, not formally closed, no PM acceptance recorded. Pull request #52 changed three protected files. `merkle/merkle_test.go` belongs to B05, and the PD-02 grant of B05 covers shared vectors and negative cases in it; the records do not say whether the grant also covers a change after the acceptance of B05. For `merkle/merkle.go` and `.github/workflows/phase1-tests.yml`, no PD-02 grant or start instruction for this change is in the project records, and PD-14 = (a), as recorded on 2026-12-22, leaves `merkle.go` unchanged. The change makes `merkle.Root` refuse hex that is not lowercase; it is stricter, and tests pass. The PM's 10:34 instruction says that no ledger code is authorised. The PM is asked to confirm the change afterwards or to have it reverted `[CẦN PM XÁC NHẬN]`. It is not B02, B03 or B04 code; `main.go` is unchanged, and the close operations stay disabled.

**Eighteenth update 2026-12-26 (documentation only).** PM decisions received 2026-12-26 12:55, 13:33 and 14:23 +07:00 (records: `PM_DECISION_RECORD_2026-12-26_1255_WP07_SIGNATURE.md`, `PM_DECISION_RECORD_2026-12-26_1333.md`, `PM_DECISION_RECORD_2026-12-26_1423_RC1_TAG.md`, external archive):
- **12:55, WP-07:** the PM signed the 17 risk items of the package, revision 2 (SHA-256 `e3cc07aa19eccdd2a7906b1491f7213afd5543ad79a4aa40e373e6f54b3a5708`). The values are in section 9 of the release notes. No finding is closed.
- **13:33, order of work:** merge of #80 approved; WP-08 on the merged commit; a tag first, and only then the Fabric deployment and benchmark, because a Fabric deployment ends the validity of the WP-07 signature. The signature is valid for the Line A candidate under the conditions of the package and ends when Fabric deployment, real data or Line B starts; changed code needs a new look at the affected items.
- **D-14 (B03 and B04):** outside Line A of Phase 1. The close operations stay disabled. The B03 questions stay open for later.
- **L-001:** does not block RC1 of Line A. It **blocks a real release and real data**. It stays open (PD-03 = C against Q-11) until WP-17 or a new decision.
- **WP-H** (connecting `nested_group_oof` to `main.py`) is approved to start after RC1, with the three flags kept `false` and `config.yaml` unchanged. Not done at the time of this update.
- **14:23, RC1:** annotated tag `phase1-line-a-rc1` ordered on `d35c67735ece0ce1e0144cd61055755ab99731f6` (merge of #80), "NOT release-ready. Synthetic data only.", no GitHub release. WP-08: 12 checks, CI run 51907490798, independent review PASS WITH FINDINGS. T-CI-01 rests on that run, accepted by the PM, because a tag starts no workflow. The evidence bundle stays internal (SHA-256 `57b5c719c65808af0676b176b3e4569cb3f7a863bfdc057d93e63b2844ab3552`). The tag accepts no package and closes no finding. `main` moved on after the tag (#81).
- **`Pic_interface.docx`:** removed from the tree in #43, still readable in the public history from `e11a601`; its metadata holds a person's name. PM decision: no history rewrite and no force push, so that the SHA chain of the evidence stays; a further measure only on a separate request.

**Notice, 2026-12-22:** PR #13 merged code labelled I01a, A01, A02 and an opening store to `main` (`844e22d`, 19:31 +07:00). It changes the protected files `main.py` and `src/secrets_store.py`. No G2 approval, PD-02 authorisation, PD-05 legal confirmation or start instruction for it is recorded in these documents. The merge is not an acceptance. **PM decision received 2026-12-22 20:38 +07:00: option K.** The code stayed on `main` as NOT ACCEPTED at that time and was to be corrected through each WP; I01a, A01 and A02 were accepted later, each within its stated limits. This is not a retroactive approval.

Statuses recorded on 20 Dec are kept and marked "was …". **G2 is APPROVED since 2026-12-22 21:00 +07:00.** This register starts no work package and changes no source code.

## Summary

| ID | Status | Blocks G1 | Blocks G2 | Needed by (old B′ model of 20 Dec; all dates are historical, and new dates follow from T0 under plan K, approved 2026-12-22 20:38 +07:00) |
|---|---|---|---|---|
| PD-01 | **APPROVED** (B-Defer, PM instruction received 20 Dec 2026) | — | — | — |
| PD-23 | **APPROVED** (B′ planning baseline, PM instruction received 20 Dec 2026) | — | — (resolved; Lead named 2026-12-22 20:53) | — |
| PD-30 | **APPROVED** (option b, fail-closed default, PM instruction received 20 Dec 2026) — planning decision; remediation B03-FC merged (PR #25) and accepted at unit level (2026-12-23 13:06) | — | — (boundary applies) | — |
| PD-02 | **GRANTED CONDITIONALLY**, one per WP (PM 2026-12-22 20:38) — **in effect for A01 and A03-MSR** (started 2026-12-22 21:16) **and for B01 and B05** (started 22:51) **and for B03-FC** (started 2026-12-23 00:07) **and for B04-FC** (started 2026-12-23 02:27) **and for A02** (started 2026-12-23 13:36, synthetic data only) **and for A04-R and then A05** (2026-12-24 08:30, `main.py` and `predict.py` only). A01 also covers two lines of `config.yaml`; a third line, `data.origin`, was allowed on 2026-12-23 19:39; and, for T-LS-07 only, `predict.py`. I01 has zero protected files and needs none. Was OPEN | — | — (decided; was "Yes") | end of 21 Dec |
| PD-03 | **DECIDED — Option C** (with conditions; synthetic/research data only in Phase 1; L-001 unresolved residual risk; PM 2026-12-21/22) — was OPEN (20 Dec) | — (resolved with conditions) | — (resolved with conditions; conditions bind A01, A02, real-data use) | end of 21 Dec |
| PD-04 | **DECIDED — (a)** (operator supplies `BALLOT_SALT_KEY`; secret paths outside the work tree; PM 2026-12-22) — was OPEN (20 Dec) | — | — (resolved; was "Yes (A01)") | end of 21 Dec |
| PD-06 | **DECIDED — (a)** (image hash stays in the commitment; no filename↔pseudo_id map; PM 2026-12-22) — was OPEN (20 Dec) | — | — (resolved; was "Yes (A02, B01)") | end of 21 Dec |
| PD-07 | **DECIDED — (a)** (technical labels only; A-009 to be fixed inside A03; PM 2026-12-22) — was OPEN (20 Dec). Operator attestation: **WAIVED** (PM 2026-12-22 21:00), not received | — | — (waived; was "Yes (operator attestation)") | end of 21 Dec |
| PD-10 | **DECIDED — (a)** (`imgidx` in `BallotPrivate`, synthetic data only; PM 2026-12-22) — was OPEN (20 Dec) | — | — (resolved; was "Yes (B01)") | end of 21 Dec |
| PD-11 | **DECIDED — (a)** (new test channel; refs not carried over are released, in B03; PM 2026-12-22) — was OPEN (20 Dec) | — | — (resolved; was "Yes (B01, B02)") | end of 21 Dec |
| PD-14 | **DECIDED — (a)** (lowercase only, in `requireHex`; `merkle.go` unchanged; PM 2026-12-22) — was OPEN (20 Dec) | — | — (resolved; was "Yes (B01, B05)") | end of 21 Dec |
| PD-31 | **DECIDED — (a)** (visibility at ledger level accepted and documented; Q-06 NOT_IMPLEMENTED; PM 2026-12-22 20:38) — was OPEN | — | — (start gate of B04-FC satisfied; its other gates remain) — was "No; B04-FC must not start without a written PD-31 decision", before that "Yes (B04-FC)" | 8 Jan (B04-FC start) |
| PD-05 | **PM: option (a)** (2026-12-23 13:27). LEGAL CONFIRMATION REQUIRED, not received | — | **No** (2026-12-22: not a G2 prerequisite; the PM lifted the A02 start gate on 2026-12-23 13:36 for synthetic data only) — was "Yes (A02)" | before any real ballot image |
| PD-09 | **DECIDED — option B** (PM 2026-12-23 19:39): history kept, exposure stated in the release notes, file names in one CSV file replaced (PR #35) | — | — | — |
| PD-32 | LEGAL CONFIRMATION REQUIRED | — | No (A01 may start with retention marked unresolved) | 14 Jan (I03 start) |
| LB-OPEN (legal basis for opening commitments) | LEGAL CONFIRMATION REQUIRED | — | not listed in package [CẦN PM XÁC NHẬN] | before any real opening |
| FAB-Q04 (Fabric deployment-level Q-04) | NOT VERIFIABLE | — | — | release readiness |
| G1 | **APPROVED WITH CONDITIONS** (PD-03 Option C; PM 2026-12-21/22) — was OPEN / NOT APPROVED (20 Dec) | — | — | end of 21 Dec |
| G2 | **APPROVED** (PM 2026-12-22 21:00; operator attestation waived, not received) — was OPEN / NOT APPROVED. G2 starts no WP (G2-1 and G2-6 met. Conditional G2 option B approved; PD-05 was the start gate of A02 until 2026-12-23 13:36) | — | — | end of 21 Dec |

## Decision records

### PD-01 — Deliverable B path
- **Question:** proceed with Deliverable B (Flask security demo) now, or defer until the original BA exists?
- **Options:** (a) B-Defer; (b) B-Prov on a PM-signed provisional spec; (c) B-Full now.
- **Security/integrity:** B-Defer reports no DEMO-AC, so no unsupported demo claim.
- **Privacy:** none added.
- **Cost/schedule/maintenance:** B-Defer frees capacity for the MSR (19.25 pd). Deliverable B = NOT STARTED.
- **Evidence:** PM instruction 20 Dec 2026 (approval); `PM_DECISION_BRIEF.md` PD-01 (restart conditions).
- **Owner:** PM. **Status: APPROVED — B-Defer.** **Blocks:** neither gate.

### PD-23 — Release scope and schedule
- **Question:** which planning baseline?
- **Options:** B′ (expected RC 18 Jan 2027, PM acceptance 19 Jan); B (≈ 8 Jan, met only in the optimistic scenario); C (exclude A02; needs A02-X).
- **Security/integrity:** B′ keeps A02 (opening store, A-AC-27) in the MSR. C would need the fail-closed A02-X controls.
- **Privacy:** B′ keeps the A02 privacy controls in scope.
- **Cost/schedule/maintenance:** MSR 19.25 pd. RC 7 Jan (optimistic, conditional), 18 Jan (expected), 28 Jan (conservative). B′ buffer 0.93 working days. Holds only if start-of-work decisions arrive by the end of 21 Dec; offset 2 → day 19.07 misses B′. (Model of 20 Dec; that deadline has passed.)
- **Evidence:** PM instruction (approval); `M02_capacity_calculation.md` §3–§3a.
- **Owner:** PM. **Status: APPROVED — B′ planning baseline.** These are planning estimates, not delivery commitments.
- **Schedule status (PM instruction received 2026-12-22 17:51 +07:00):** the 22 Dec start milestone is **MISSED** under the old B′ model. The old dates are kept as history. The PM approved plan K on 2026-12-22 at 20:38 +07:00 (RC = T0 + 14 working days, most likely scenario; T0 = 2026-12-22 since the start instructions of 21:16). The earlier proposal is `B_PRIME_SCHEDULE_PROPOSAL_2026-12-22.md` (external archive).
- **Blocks:** G1 item closed. For G2-6 see `G1_G2_FINAL_REASSESSMENT.md`: met since the Lead was named (PM 2026-12-22 20:53). The Member 1 reallocation was marked `[Assumption: PM confirms in PD-23]` until the PM named Members 1 to 3 and approved plan K on 2026-12-22 at 20:38 +07:00.

### PD-30 — Q-04 while B03 is deferred
- **Question:** how to stop an unapproved final set while full dual control (B03) is deferred?
- **Options:** (a) snapshot-bound approval B03-A (+2.00 pd; misses B′); (b) CommitBatch, AttestEmptySet and Supersede disabled (B03-FC); (c) full B03.
- **Security/integrity:** (b) is implemented by B03-FC and makes these workflows fail closed at chaincode level. **Current state at source level: on `main` since PR #25 (read at `718e4bd`), `CommitBatch`, `AttestEmptySet` and `ProposeSupersedeExpectedSet` return `DISABLED_PENDING_B03_Q04` as their first statement.** Until PR #25, they were enabled (read at `9be8404` and `d5a2bee`). B03-FC is accepted at unit level only. It is not a deployment-level control. `LockExpectedSet` is not final approval. Finding B-026 (P1, close unbound to snapshot) is open. It is not reachable through the chaincode on `main` since PR #25; it stays open until B03, because another chaincode package can leave out the guard. Source-level reachability does not by itself establish practical exploitability on a deployed Fabric network.
- **Privacy:** none.
- **Cost/schedule/maintenance:** (b) is inside the 19.25 pd.
- **Evidence:** PM instruction (approval); `PM_DECISION_BRIEF.md` PD-30; A-AC-23.
- **Owner:** PM. **Status: APPROVED — option (b), fail-closed default** (implemented at chaincode level by B03-FC, PR #25; accepted at unit level, 2026-12-23 13:06).
- **Boundary kept:** no claim that Q-04 is guaranteed at deployment level. See FAB-Q04. PD-30(b) is implemented in the chaincode on `main` since PR #25: closing, empty-set attestation and supersede are disabled there. These documents change no source code and enable nothing.
- **Blocks:** neither gate.

### PD-02 — Protected-file authorisation per WP
- **Question:** which WPs may touch which protected files?
- **Options:** (a) written authorisation per WP, MSR WPs only; (b) authorise nothing now (MSR cannot start); (c) a different mapping. No blanket authorisation is proposed.
- **Security/integrity:** per-WP scope limits change surface. Protected files include chaincode, `predict.py` and `configs/config.yaml`.
- **Privacy:** A01/A02 touch `secrets_store.py` (salt handling).
- **Cost/schedule/maintenance:** without it no MSR WP can start. Each day late moves the RC one day.
- **Evidence:** `M02_master_workplan.md` §5 (mapping; every mapped row "not granted"; rows with no mapped WP show "—").
- **Owner:** PM. **Status: GRANTED CONDITIONALLY** (PM decision received 2026-12-22 20:38 +07:00). Was OPEN. One separate authorisation per WP, only for the files and the intended changes in section 6 of `PHASE1_APPROVAL_PACKAGE_2026-12-22.md` (external archive). Example: A01 may change `main.py` only for start-up checks and path resolution.
- **In effect for A01, A02, A03-MSR, A04-R, A05, B01, B05, B03-FC and B04-FC.** Each authorisation takes effect only after G2 is approved and the PM has sent the written start instruction for that WP. G2 is approved (2026-12-22 21:00 +07:00). A01 and A03-MSR have start instructions of 2026-12-22 21:16 +07:00, B01 and B05 of 22:51, B03-FC of 2026-12-23 00:07, B04-FC of 2026-12-23 02:27, and A02 of 2026-12-23 13:36, so only their protected files may be changed, and only as section 6 describes. The PM added `predict.py` to A01 at 22:51, for T-LS-07 only. The PM added two error texts in `main.go` to B03-FC on 2026-12-23 00:34, text only.
- **WPs covered:** A01 (since 2026-12-22 also `configs/config.yaml`, only the `results_dir` and `processed_npz` lines, and, since 2026-12-22 22:51, `predict.py` for T-LS-07 only), A02, A03 (MSR: `predict.py` only), B01, B03-FC, B04-FC, B05. **Not covered:** contingent A02-X; stretch A03 remainder (`configs/config.yaml`); the ledger files for B02, B03 and B04 (PM 2026-12-24 10:34). A04-R and A05 are covered since 2026-12-24 08:30. `merkle/merkle.go` is not requested (PD-14).
- **I01 exception (PM Option B; PM written instruction received 2026-12-21 19:13 +07:00; exact Q-12 definition and documentation scope confirmed in the PM instruction received 2026-12-22 00:53 +07:00):**
  - I01 stays outside the PD-02 protected-file authorisation list.
  - I01 has **zero protected files**, so it needs no separate protected-file authorisation.
  - This is **not** an implementation authorisation for I01 or for any file.
- **Blocks:** nothing further for G2. It was a G2 blocker until 2026-12-22.

### PD-03 — Salt custody architecture and Q-11 interpretation
- **Question:** where is the per-ballot salt held, and does a PDC count as "off-ledger" under Q-11?
- **Options:** A — external secret manager; B — Org3 encrypted vault + escrow; C — keep salt in PDC (only if the PM rules that PDC satisfies Q-11).
- **Note on Option C (2026-12-22):** the condition in parentheses above is the original package wording and is kept unchanged. The PM selected Option C, but no verified PM record of that ruling exists. See *Q-11* below.
- **Security/integrity:** under A/B, Org3 cannot verify a commitment without the operator's salt. Under C, B-014 remains a documented privacy risk.
- **Privacy:** if PDC counts as ledger, Q-11 is currently violated (L-001).
- **Cost/schedule/maintenance:** A or B needs B07 (≥ 2.0 pd) and misses B′ per the generated sensitivity table. C costs nothing now.
- **Evidence:** `M01_salt_custody_options.md`; L-001 (`main.go:283`, `:302` at `d5a2bee`, STATIC).
- **Owner:** PM. **Status: DECIDED — Option C** (PM written instruction received 2026-12-21 19:13 +07:00; exact Q-12 definition and documentation scope confirmed in the PM instruction received 2026-12-22 00:53 +07:00). Was **OPEN** on 20 Dec.
- **Mandatory conditions (PM):**
  1. The salt remains stored as hexadecimal data in the Private Data Collection (PDC) at `main.go:283` (`:302` at `d5a2bee`).
  2. L-001 remains an **unresolved residual risk** (see *Residual risks*).
  3. Image filenames must be removed from CSV output (A-003, A02). Status: **implemented in A02** (PR #33), accepted with fake models and synthetic data (2026-12-23 19:39).
  4. A missing or empty `BALLOT_SALT_KEY` must fail closed. Required before A01 acceptance — code merged to `main` in PR #13 (`844e22d`, 2026-12-22) without a PD-02 authorisation; not accepted at that time. A01 was corrected in PR #17, #22, #23 and #33, and accepted on 2026-12-23 at 19:39 with fake models and synthetic data. The later conditional PD-02 grant is not retroactive.
  5. The unsafe local fallback-key mechanism (`modules/ballot-validation-ai/src/secrets_store.py`) must be removed. Required before A01 acceptance — code merged to `main` in PR #13 (`844e22d`, 2026-12-22) without a PD-02 authorisation; not accepted at that time. A01 was corrected in PR #17, #22, #23 and #33, and accepted on 2026-12-23 at 19:39 with fake models and synthetic data. The later conditional PD-02 grant is not retroactive.
  6. Option C applies **only to research and synthetic data in Phase 1**.
  7. Real election images or data must not be used before (a) legal confirmation under Q-12 and (b) the salt-custody upgrade to an external secret manager/KMS or custody separation.
- **Q-12 (PM definition):** `[LEGAL CONFIRMATION REQUIRED] — Cấm sử dụng ảnh/dữ liệu bầu cử thật trước khi có kết luận pháp lý; toàn bộ kiểm thử hiện tại chỉ chạy trên dữ liệu giả lập.`
- **Q-12 scope — open question [CẦN PM XÁC NHẬN]:** the planning package records Q-12 more broadly: "Synthetic data only until legal clearance; no policy-flag flipping; no training/OOF without written approval" (`M01_open_decisions.md`). Whether the broader clauses remain applicable is unresolved. This update changes no authorisation flag and authorises no training or OOF.
- **Q-11 — compliance UNRESOLVED [CẦN PM XÁC NHẬN]:** no verified PM record states whether PDC satisfies Q-11. The Option C decision and proof of Q-11 compliance are separate matters (PM instruction received 2026-12-22 17:51 +07:00). L-001 is accepted as residual risk for synthetic research data only. It is not resolved.
- **Planning consequence per package** ("A or B needs B07"): B07 is not added to the Phase 1 MSR. This is not a new PM decision.
- **Blocks:** neither gate any more; G1 is approved with these conditions. Historical wording (20 Dec): "G1 (decides an MSR boundary) and G2. Whether Q-11 is a legal interpretation is outside this register; the package treats it as a PM interpretation." Independent review is recommended assurance only, not a mandatory G1 criterion.

### PD-04 — Salt key source and secret locations
- **Question:** key source for fail-closed A01, and where per-run key records, salt ciphertext and derived data live.
- **Options:** (a) operator-supplied environment variable now, KMS in Phase 2; (b) KMS/HSM now.
- **Security/integrity:** (a) relies on operator handling. When `BALLOT_SALT_KEY` was not set, the code up to `88efe73` (`modules/ballot-validation-ai/src/secrets_store.py`, `encrypt_salts`) generated a fallback key and wrote it beside the salt ciphertext with the suffix `.key_PROPOSED_FALLBACK_NOT_KMS`. Since `844e22d` (PR #13) the code stops instead. Whether any such files exist on operator machines is not known; none is tracked in the repository. How such files are handled needs a decision.
- **Privacy:** `results_dir` was inside the work tree (`config.yaml:88`) until A01 moved it out (PR #17; accepted with A01 on 2026-12-23). Since `844e22d` (PR #13), the salt file and the opening store are written to `BALLOT_SECRETS_DIR`, outside the work tree.
- **Cost/schedule/maintenance:** (a) fits the schedule. (b) needs infrastructure that does not exist.
- **Evidence:** `PM_DECISION_BRIEF.md` PD-04.
- **Owner:** PM. **Status: DECIDED — option (a)** (PM decision received 2026-12-22 20:08 +07:00; paths settled 20:10). Was **OPEN** on 20 Dec.
- **Decision:**
  1. The operator supplies `BALLOT_SALT_KEY` as an environment variable.
  2. Keys, ciphertext, results, derived data that holds secrets, and real election data stay outside the git work tree. Real election data also stays prohibited under Q-12.
  3. Synthetic input data may stay in the tree only if git ignores it. It is never committed.
  4. The `results_dir` and `processed_npz` lines of `configs/config.yaml` are in A01's conditional PD-02 authorisation. No other line of that file was, until the PM allowed the `data.origin` line on 2026-12-23 at 19:39. Approved values (PM 2026-12-22 20:53): `results_dir: ../../../electoral-local/results` and `processed_npz: ../../../electoral-local/processed/dataset.npz`. A01, started on 2026-12-22 21:16 +07:00, applies them.
- **Implemented on `main` by A01 (PR #17), accepted with A01 on 2026-12-23:** the default paths now point outside the work tree. The code that wrote fallback keys was removed by PR #13 (`844e22d`).
- **Blocks:** nothing further for G2. A01 was started on 2026-12-22 21:16 +07:00. Still open [CẦN PM XÁC NHẬN]: how to handle existing `*.key_PROPOSED_FALLBACK_NOT_KMS` files on operator machines.

### PD-06 — image_sha256 in the commitment; hash-chain classification
- **Options:** (a) keep the hash in PDC only; the hash chain carries no plaintext; (b) drop the image hash from the commitment.
- **Also:** is any filename↔pseudo_id map allowed? Proposed default: none.
- **Security/integrity:** (b) weakens B01 duplicate detection.
- **Privacy:** (a) keeps an image-confirmation channel for image holders (see PD-10).
- **Cost/schedule/maintenance:** both fit.
- **Evidence:** PM brief PD-06.
- **Owner:** PM. **Status: DECIDED — option (a)** (PM decision received 2026-12-22 19:31 +07:00). Was **OPEN** on 20 Dec. The image hash stays in the commitment, in the private collection only. The hash chain must carry no plaintext. No filename↔pseudo_id map is allowed. On `main` `844e22d` (PR #13), `main.py` writes commitments only; not accepted at that time. A02 (PR #33) also removed the plaintext writer, and is accepted with fake models and synthetic data.
- **Blocks:** nothing further for G2.

### PD-07 — predict.py until a mapping is approved
- **Options:** (a) technical-only output (no verdict strings); (b) disable the CLI.
- **Status of option (a) on 20 Dec:** selected as the design direction in the PM instruction, but no written approval is recorded. A-001 is P1. It becomes P0 only if an old run directory exists on an operator machine; that needs a written operator attestation, and none is recorded.
- **A-009** (P1, unsafe model load in `predict.py`) handling options: (i) A05 in stretch; (ii) minimal fix inside A03 (~0.5 pd, needs PD-02); (iii) accepted risk in the release notes.
- **A-009 check on 20 Dec [Verified]:** the traceability matrix shows A-009 → A05, **DEFERRED**, NOT STARTED. No accepted-risk record and no remediation approval exist.
- **Security/integrity:** (b) is safest; (a) keeps tooling.
- **Privacy:** none.
- **Cost/schedule/maintenance:** A03 MSR 1.0 pd either way (package, 20 Dec). With A-009 option (ii): 1.5 pd.
- **Evidence:** PM brief PD-07; `M01_track_A_traceability_matrix.csv` row A-009.
- **Owner:** PM. **Status: DECIDED — option (a)** (PM decision received 2026-12-22 20:08 +07:00; A-009 scope confirmed 20:10). Was **OPEN** on 20 Dec. `predict.py` must give technical labels only and must not merge BLANK into invalid. Implemented on `main` by A03-MSR (PR #18); accepted at unit level (PM 2026-12-22 22:51).
- **A-009: option (ii).** Before it loads any model, A03 will check the SHA-256 of all three model files against the manifest of the same run. If a hash is missing or differs, nothing is loaded. It will call `torch.load` with `weights_only=True` and raise `requirements.txt` to `torch>=2.6`. Effort +0.5 person-day (A03 MSR 1.5). **The finding stays OPEN** until A03 is implemented and verified. A03-MSR was merged in PR #18 and accepted at unit level (PM 2026-12-22 22:51); the PM keeps the finding OPEN, mitigated. The fix reduces the risk but does not remove it: the manifest sits beside the models, `joblib` files are pickle files, and other `torch.load` calls (`src/train_cnn.py:94`, `:115`) are outside its scope.
- **Waived by the PM (2026-12-22 21:00 +07:00), not received:** the written operator attestation that no old run directory exists. The state of the operator machines is unknown. If one exists, A-001 is P0. A03 was merged on 2026-12-22 (PR #18), so the rule to disable `predict.py` now applies only to copies from before that merge.
- **Blocks:** nothing further for G2 (waived 2026-12-22 21:00 +07:00). The attestation was also a start condition of A03-MSR; the PM extended the waiver to it on 2026-12-22 21:16 +07:00.

### PD-10 — Duplicate identity key (B-001)
- **Options:** (a) declared image-hash index in `BallotPrivate`; (b) no image index, rely on commitment uniqueness.
- **Security/integrity:** neither stops a dishonest operator. (a) catches accidental resubmission but needs a supersede correction path.
- **Privacy:** (a) lets an image holder confirm recording via the hashed PDC key.
- **Cost/schedule/maintenance:** inside B01 3.5 pd.
- **Evidence:** PM brief PD-10.
- **Owner:** PM. **Status: DECIDED — option (a)** (PM decision received 2026-12-22 19:31 +07:00), for **Phase 1 synthetic data only**. Was **OPEN** on 20 Dec.
- **Accepted limit:** supersede does not release an image entry, so a wrongly recorded image has no correction path. The remedy is a new test channel.
- **Blocks:** nothing further for G2.

### PD-11 — Ledger migration and set semantics
- **Options:** (a) fresh test channel, new chaincode sequence, discard test state; (b) migration script. Also: the `refowner` transfer rule on supersede.
- **Security/integrity:** (a) avoids migration defects. No production data exists [Assumption per package].
- **Privacy:** (a) also discards existing PDC salts (`blockToLive: 0`).
- **Cost/schedule/maintenance:** (a) is simplest.
- **Evidence:** PM brief PD-11.
- **Owner:** PM. **Status: DECIDED — option (a)** (PM decision received 2026-12-22 19:31 +07:00). Was **OPEN** on 20 Dec.
- **`refowner` rule (for B03, deferred):** ownership moves from a SUPERSEDED set to the set that replaces it. A ref that the new set does not include is released.
- **Blocks:** nothing further for G2.

### PD-14 — Hex case rule
- **Options:** (a) lowercase only, reject others; (b) normalise to lowercase.
- **Security/integrity:** (a) is strict but changes Go behaviour (`hex.DecodeString` accepts uppercase). Applied inside Merkle it touches protected `merkle/merkle.go`, which is mapped to no WP. (b) is tolerant and keeps Python/Go parity.
- **Privacy:** none.
- **Cost/schedule/maintenance:** small.
- **Evidence:** PM brief PD-14.
- **Owner:** PM. **Status: DECIDED — option (a)** (PM decision received 2026-12-22 19:31 +07:00; T-MRK-01 wording approved 20:08). Was **OPEN** on 20 Dec. Lowercase is enforced in `requireHex` (`main.go`) by B01 (PR #20, on `main`), accepted at unit level (2026-12-23 13:06). `merkle/merkle.go` stays unchanged and is not added to PD-02. T-MRK-01 is adjusted; A-AC-12 is unchanged.
- **Blocks:** nothing further for G2.

### PD-31 — Q-06 while B04 is deferred
- **Options:**
  - (a) accept as a Fabric property; Q-06 reported NOT_IMPLEMENTED;
  - (b) hash CIDs (≈ 1.0 pd, not in schedule);
  - (c) channel or ACL change (configuration; not authorised);
  - (d) endorsement targeting (client rule or configuration; not authorised).
- **Security/integrity and privacy:** raw CIDs and creator certificates are visible to all channel members, including Org1.
- **Cost/schedule/maintenance:** (a) costs nothing; (b) +1.0 pd.
- **Evidence:** PM brief PD-31.
- **Owner:** PM. **Status: DECIDED — option (a)** (PM decision received 2026-12-22 20:38 +07:00). Was OPEN. Q-06 is reported NOT_IMPLEMENTED.
- **Blocks:** nothing further. The written decision that B04-FC needed now exists. B04-FC was started on 2026-12-23 02:27, after B03-FC was merged.
- History (20 Dec): "Blocks: G2 for B04-FC … Giving G2 on 21 Dec presupposes PD-31 by that date [CẦN PM XÁC NHẬN]". The PM has now answered that question.

### PD-05 — Identity fields on the synthetic ballot template `[Legal confirmation needed]`
- **Options:** (a) accept for synthetic data only, document as a limit, forbid real ballots of this form; (b) mask the identity region before processing (code outside the template); (c) authorise a template change (breaks the preservation rule).
- **Security/integrity:** not affected.
- **Privacy:** A-006 — synthetic images draw name, birthdate and ID next to the marks.
- **Cost/schedule/maintenance:** (a) 0; (b) ≈ 0.5 pd.
- **Evidence:** PM brief PD-05; `draw_ballot_template` is protected and unchanged.
- **Owner:** PM + legal. **Status: the PM chose option (a) on 2026-12-23 at 13:27 +07:00. LEGAL CONFIRMATION REQUIRED, not received** (not a PM-only decision). Under (a), every annotated image must be treated as LOCAL_SECRET (package requirement; T-PRIV-09 passes in A02 with fake models). Real ballots of this form are forbidden.
- **Blocks (updated 2026-12-22, PM Conditional G2 option B):** PD-05 is **not** a mandatory prerequisite for the G2 decision. It was the start gate of A02 (30 Dec in the old B′ model, historical). The PM lifted that gate on 2026-12-23 at 13:36, for synthetic data only. The legal confirmation still blocks any real ballot image.
- History (20 Dec): "Blocks: G2 (A02), needed by 30 Dec (expected)."

### PD-32 — Retention periods, small-cell threshold, AUDIT_RESTRICTED readers `[Legal confirmation needed]`
- **Options:** supply values, or confirm the proposals in `M01_local_secret_controls.md`. Alternatively, document retention as unresolved.
- **Security/integrity:** audit-evidence retention.
- **Privacy:** small-cell suppression for aggregates. Without PD-32 no metrics file is shareable (T-XA-04/T-XA-12 BLOCKED for metrics export).
- **Cost/schedule/maintenance:** none now.
- **Evidence:** PM brief PD-32; §3a (I03 start).
- **Owner:** PM + legal. **Status: LEGAL CONFIRMATION REQUIRED.**
- **Blocks:** no gate formally. It blocks the metrics export, the I03 release-notes values and the opening-store retention period.

### LB-OPEN — Legal basis for opening commitments `[Legal confirmation needed]`
- **Question:** under what legal authority, and for which cases, may a single ballot commitment be opened (salt released), and who may request it?
- **Options:** (a) supply the legal basis and the closed list of reason codes before any real opening; (b) restrict the opening store to synthetic research data only and record that real openings are not permitted.
- **Security/integrity:** two-person handover and opaque case references are designed (`M01_commitment_opening_store.md`). The authority to open is not defined.
- **Privacy:** an opening re-identifies a ballot's content against a case. Whether an external complaint file could link a complainant to a commitment is unresolved.
- **Cost/schedule/maintenance:** none for planning.
- **Evidence:** `M01_commitment_opening_store.md` (single-ballot opening; retention lines marked `[Legal confirmation needed]`).
- **Owner:** legal authority + PM. **Status: LEGAL CONFIRMATION REQUIRED.**
- **Blocks:** any real opening. The package does not list it as a G2 dependency. Whether A02 may build the mechanism without it was open; the PM started A02 on 2026-12-23 at 13:36, on synthetic data only. An implementation was merged in PR #13 (`844e22d`) before this question was answered. The code refuses to open a run that is not declared synthetic. No legal rule is inferred here.

### FAB-Q04 — Deployment-level Q-04 on Hyperledger Fabric `[Unverified for this repo]`
- **Question:** could Org1 + Org2 deploy chaincode without the B03-FC guards? The guards are on `main` since PR #25 (see PD-30). The paths below are not tested.
- **Known paths:**
  1. the default MAJORITY `LifecycleEndorsement` policy would let Org1 + Org2 approve and commit a chaincode definition that lacks the guards;
  2. per-organisation chaincode packages under the endorsement policy `OutOf(2,'Org1MSP.peer','Org2MSP.peer','Org3MSP.peer')` (`modules/blockchain-ledger/network/deploy.sh:12`).
- **Options:** (a) record as a Phase 2 item / accepted limit; (b) require Org3 in the lifecycle policy (configuration change — not authorised).
- **Security/integrity:** chaincode cannot prevent either path.
- **Evidence:** no `configtx` is tracked in the repository. No Fabric network was run. Fabric documentation applicability to the declared 3.1.5 is DEFERRED (`PUBLICATION_CONTROL.md` §3).
- **Owner:** PM (+ network owner). **Status: NOT VERIFIABLE** with the current evidence.
- **Blocks:** no planning gate. It blocks any claim that Q-04 is guaranteed at deployment level, and any deployment-readiness PASS.

### Ledger design note B01 (G2-5)
- **Status: APPROVED as design baseline** (PM decision received 2026-12-22 19:31 +07:00), revision 3. Was OPEN on 20 Dec.
- DN-1: both correction gaps accepted for synthetic data; the remedy is a new test channel. DN-2: the Python half of T-DUP-05 moves to B05. DN-3: T-IMG-02 is replaced. DN-AC-1 to DN-AC-4 are approved criteria; run at unit level in PR #20, accepted with B01 (2026-12-23 13:06).
- B01 and B03-FC must reach any channel together. No ref is released before B03 is implemented.
- This is not a G2 approval, a PD-02 authorisation or a start instruction.

### G1 — Planning-readiness gate decision
- **Status: APPROVED WITH CONDITIONS** (PM written instruction received 2026-12-21 19:13 +07:00; exact Q-12 definition and documentation scope confirmed in the PM instruction received 2026-12-22 00:53 +07:00). Was OPEN, reassessed NOT APPROVED, on 20 Dec.
- **Basis:** PD-03 = Option C and its seven mandatory conditions (see PD-03).
- **Scope limits:**
  - research and synthetic data only in Phase 1;
  - real election images or data prohibited before Q-12 legal confirmation and the salt-custody upgrade;
  - L-001 accepted as residual risk, unresolved.
- **What G1 is:** a planning-readiness approval only. It is **not** a technical security certification, a verification of code, implementation authorisation, G2 approval or release approval.
- **Still open:** B-002 (P0) and B-026 (P1).
- **Independent review:** recommended assurance only, not a mandatory G1 criterion.

### G2 — Implementation-authorisation-readiness gate
- **Status: APPROVED** (PM decision received 2026-12-22 21:00 +07:00). Was NOT APPROVED. The PM wrote the approval at 20:53 and waived the missing operator attestation at 21:00. No check for old run directories or fallback key files on operator machines is recorded. If an old run directory is found, A-001 becomes P0. A03 was merged on 2026-12-22 (PR #18), so the rule to disable `predict.py` now applies only to copies from before that merge.
  - G2-5: closed. Every item was decided; the operator attestation (PD-07) was waived, not received.
  - G2-6: met. The Lead, PD-02 (conditional), Members 1 to 3, FTE 0.7 and plan K are decided. Plan K leaves 18.0 pd of work `[Assumption]`. Earlier effort basis: MSR 19.75 pd, Member 1 7.00 pd; the A02 additions are estimated at +0.5 pd `[Assumption]`, which gives 20.25 pd if I01a, A01 and A02 are done in full.
  - G2-1: met. The PM approved the addendum, revision 2. An independent delta check then found one definition (T-LS-05) that omits a condition the PM had set earlier; the correction (E-2 in `MSR_TEST_SPEC_ERRATUM_2026-12-22.md`, external archive) was approved on 2026-12-22 20:53 +07:00.
- **Conditional G2 option B (PM-approved, PM written instruction received 2026-12-21 19:13 +07:00; exact Q-12 definition and documentation scope confirmed in the PM instruction received 2026-12-22 00:53 +07:00):** PD-05 becomes an A02 start gate and PD-31 a B04-FC start gate. Neither is any longer a G2 prerequisite. PD-31 was decided on 2026-12-22 at 20:38 +07:00.
- **Path to approval (closed):** G2 needed the operator attestation, received and verified, or a written waiver by the PM. The PM gave the waiver.
- **Effect of approval:** G2 approval does not authorise MSR WPs as a group. Each WP still needs its own written start instruction.

## Residual risks

### L-001 — Salt persisted in the Private Data Collection
- **Status: OPEN — unresolved residual risk.** Not mitigated, closed or resolved.
- **Location:** `modules/blockchain-ledger/chaincode/ballot/main.go:283` (`:302` at `d5a2bee` and `718e4bd`). The salt is stored as hexadecimal data in the PDC.
- **Finding (package register):** P1. Q-11 says the salt stays off-ledger; it is persisted in private state on Org2/Org3 peers.
- **PM acceptance (PD-03 Option C, PM written instruction received 2026-12-21 19:13 +07:00; exact Q-12 definition and documentation scope confirmed in the PM instruction received 2026-12-22 00:53 +07:00):** accepted as residual risk for **research and synthetic data in Phase 1 only**.
- **Prohibition:** no real election images or data before both of the following:
  1. legal confirmation under Q-12 — `[LEGAL CONFIRMATION REQUIRED] — Cấm sử dụng ảnh/dữ liệu bầu cử thật trước khi có kết luận pháp lý; toàn bộ kiểm thử hiện tại chỉ chạy trên dữ liệu giả lập.`;
  2. the salt-custody upgrade to an external secret manager/KMS or custody separation.
- **Related A01 conditions (fail-closed `BALLOT_SALT_KEY`; fallback-key removal):** Required before A01 acceptance — code merged to `main` in PR #13 (`844e22d`, 2026-12-22) without a PD-02 authorisation; not accepted at that time. A01 was corrected in PR #17, #22, #23 and #33, and accepted on 2026-12-23 at 19:39 with fake models and synthetic data. The later conditional PD-02 grant is not retroactive.
- **Release implication [CẦN PM XÁC NHẬN]:** the package release rule lists "L-001 if PD-03 = ledger" among the open privacy blockers (`M02_master_workplan.md` §6). Because Q-11 compliance is unresolved, whether L-001 blocks release is also unresolved. L-001 is recorded here neither as a permanent release blocker nor as cleared.
- **Decided 2026-12-26 (eighteenth update):** L-001 does not block RC1 of Line A; it blocks a real release and real data; it stays open.
- **Other findings unchanged by this update:** B-002, B-026, A-001, A-003, A-004, A-005, A-009 and all others keep their status. The second update of 2026-12-22 plans a fix for A-009 in A03. It closes no finding. PR #13 (`844e22d`) changes code related to A-002, A-004 and A-005. No finding is closed by that merge.

## Not changed by this register
- No authorisation flag changed (`acceptance_policy_approved`, `oof_selection_authorized`, `nested_oof_selection_implemented`).
- No training or OOF.
- No repository file edited (as of 2026-12-20, before PR #12 was published).
- Accepted execution evidence exists for I01a (unit/contract scope), A03-MSR, B05, B01, B03-FC, B04-FC and I01b (unit level), and A01 and A02 (fake models, synthetic data; A02 with A-AC-02 INCOMPLETE) and I02 (synthetic data) only. All tests were NOT RUN on 20 Dec.
- All eighteen updates of 2026-12-22 to 2026-12-26 are documentation only. They change no source code and no protected file; the sixth, the eighth, the tenth, the twelfth, the fourteenth, the fifteenth, the sixteenth, the seventeenth and the eighteenth record start instructions that the PM gave. They change no authorisation flag, and claim no remediation of B-002 or B-026 and no readiness for real election data.
