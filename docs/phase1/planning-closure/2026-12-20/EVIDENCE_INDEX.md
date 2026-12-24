# Evidence index — final planning closure (20 Dec 2026)

This index maps the conclusions listed below to an artifact and a location. It does not cover every conclusion in the closure documents. For example, L-001, the A01 conditions, the I01 exception, B-002 and B-026 have no row here; they are recorded in `FINAL_OPEN_DECISION_REGISTER.md`.

Path conventions:
- Artifact paths are relative to the external archive `/home/claude/final-closure/`, which is outside the repository.
- `pkg:<file>` is a file inside the final package archive.
- The closure documents listed at the end of this file are in this directory when named without a path, except the rc3 addendum. The design note, the PM decision records, the test addendum and its erratum are in the external archive. Paths that start with `modules/` are repository paths.
- Raw evidence files are not committed to the repository. A matching SHA-256 shows that the bytes are unchanged. It does not prove who wrote a file.

### Archive status and limits

Source: PM instruction received 2026-12-22 18:33 +07:00.

- **Temporary use only.** The PM allows the current archive to be kept for the planning and research stage.
- **Location.** The archive is local to one cloud workspace. Access depends on that workspace staying available and on its permissions.
- **No guarantee.** Its persistence, backup, retention and long-term availability are not guaranteed.
- **Not durable storage.** It is not WORM storage and not a durable long-term archive.
- **Not in the repository.** Reviewers of a Git repository or pull request may be unable to open the files listed here.
- **Before final acceptance or any real-data scenario,** migration to a durable archive with access controls and hash verification must be evaluated.

## Integrity anchors

| Artifact | SHA-256 | Result |
|---|---|---|
| `baseline/Electoral-System-M00-M02-v2.3.1.zip` (base) | `359fd86909bbe6e994a382da674d5b0f03fba2f5242f7b05fc1384d9e4e6fe74` | Matches the checksum delivered with v2.3.1. Inventory 75/75 OK (`baseline/inventory_check.txt`, 2026-12-20T17:35:01+07:00) |
| **`out/Electoral-System-M00-M02-v2.3.2.zip` (build rc4, FINAL)** | **`d894c06ac975f061ba3efd3462e4f920ed47917bd78b933c0e32220cd54e4e45`** | Inventory 77/77 OK (author 17:48 +07:00; Agent D independently) |
| `out/…superseded-rc3` | `c07a7dc938609da5f93260c9a0bfc2d2f6101472d0da2f2d65094551083126dc` | Superseded (Agent D addendum rc3: FAIL) |
| `out/…superseded-rc2` | `f9521291e20314441ff299bdccbb298f137556992ad9129fdaeaa9d837f672f7` | Superseded (Agent D main re-check: FAIL) |
| `out/…superseded-rc1` | `d8bae9486e5377db0b40fb6e50c8004f45816c49992c1bbee59a377dc92959d3` | Superseded during review |
| `out/…superseded-incomplete-layout` | `202c134795cb3ed679e32273e3288f237c370b0d320bbb4189ddbd8212af08ce` | Superseded (no `generator/`, `reviews/`) |
| `evidence/PM_instruction_2026-12-20_final_closure.txt` | `394d6d77ad3bf8d0bc738736afa614293f97703f303d63f75101d86b7725008b` | Copy of the PM instruction of 20 Dec 2026; approvals in §6 (lines 215–222), no approval date stated |
| `evidence/PM_instruction_v2.3.1.txt` | `2eeea2e04ab822641e2b73d1303cad0333c3ddb186896aee727e81ef4288e470` | Previous instruction (B′ proposal, R2) |
| `evidence/PM_instruction_2026-12-21_1913.txt` | `ca3d30bfa2ec806ff6b455480e855c008c52569c34afc7ac92602564f120a3c2` | Exact copy of the PM instruction received 2026-12-21 19:13 +07:00 (G1, PD-03 Option C, Conditional G2 option B, I01 exception). Kept outside the repository; verified 2026-12-22 |
| `evidence/PM_instruction_2026-12-22_0053.txt` | `484d6c1d08e508209cba5f8f03ff5475209846908102e98f1bf0a2577457ee75` | Exact copy of the PM instruction received 2026-12-22 00:53 +07:00 (exact Q-12 definition; confirms G1 and PD-03). Kept outside the repository; verified 2026-12-22 |
| `evidence/PM_instruction_2026-12-22_1751.txt` | `931fde1cca1ea3967edeaf26226cf6d15f7ab930fa2ccd52677c4a494a01dd8b` | Exact copy of the PM instruction received 2026-12-22 17:51 +07:00 (17:10 instruction not confirmed; evidence archive location; B′ start MISSED; current statuses). Kept outside the repository; verified 2026-12-22 |
| `evidence/PM_instruction_2026-12-22_1833.txt` | `0029e15956b6b16a1e91beaf37f3fec0aa806a7616b0231c1a548c34991ad0a1` | Exact copy of the PM instruction received 2026-12-22 18:33 +07:00 (temporary status of this archive; I01a criteria and schedule proposals). Kept outside the repository; verified 2026-12-22 |
| `evidence/PM_instruction_2026-12-22_1844.txt` | `406dc49b014ed29b2dbb43167841988d724ae934e60ef77ef7ccd07b6e3951ba` | Exact copy of the PM instruction received 2026-12-22 18:44 +07:00 (I01a acceptance on synthetic fixtures only; producer verification assigned to A02). Kept outside the repository; verified 2026-12-22 |
| `evidence/PM_instruction_2026-12-22_1852.txt` | `fc13d2fab72f706ac7a791a4bb7a35b079191cc298f43e8b6af871059ae3fdaa` | Exact copy of the PM instruction received 2026-12-22 18:52 +07:00 (I01a criteria approved, not run; `schema_version` assigned to A02; design-note approval before the G2 request). Kept outside the repository; verified 2026-12-22 |
| `evidence/PM_instruction_2026-12-22_1906.txt` | `2c10590d51d43b13f544c750b916bdcb39a81469cca3cf355a1ea39fbb4027d2` | Exact copy of the PM instruction received 2026-12-22 19:06 +07:00 (delivery of Member 1; preflight; `schema_version` is the JSON integer 1; no WP authorised). Kept outside the repository; verified 2026-12-22 |
| `evidence/PM_instruction_2026-12-22_2018.txt` | `b2efaf3fd52377e8bfb5aef25bcd6460b39557fe83a77c0233e3845faebafa96` | Exact copy of the PM instruction received 2026-12-22 20:18 +07:00 (delegation of technical authority; current statuses; A-009 rules; MSR 19.75 pd; G2 not approved). Kept outside the repository; verified 2026-12-22 |
| `LEDGER_DESIGN_NOTE_B01_DRAFT_2026-12-22.md` | `3c4e705740cef24869b253924664687e85a8780be41e012a535ff0f3ec137559` | Ledger design note B01, revision 3. Approved by the PM on 2026-12-22 19:31 +07:00. The file header still says DRAFT, because the approved bytes are frozen |
| `PM_DECISION_RECORD_DESIGN_NOTE_B01_2026-12-22.md` | `6240fb27c5e530422d534e747c87cf50ec9d9f942431baeac0c7823f26a90db3` | Record of the PM decisions received 2026-12-22 19:31, 20:08 and 20:10 +07:00 and of the documentation permission of 20:11. The instructions came as chat text, not as files. The record holds a transcription, so its hash does not prove the original text |
| `MSR_TEST_SPEC_ADDENDUM_2026-12-22.md` | `bd560691995e10fdcae15ef36a391f4c1153d0967d0b6cc08d3f6acbf46ae273` | Definitions for new and changed MSR tests, revision 2. APPROVED by the PM on 2026-12-22 20:38 +07:00; NOT RUN. The file header still says PROPOSED, because the approved bytes are frozen |
| `MSR_TEST_SPEC_ERRATUM_2026-12-22.md` | `37cdda8a338baff26765a8e2474214da1297564c638d072df48122258d4aabb8` | Four corrections to the addendum after the delta check. The PM approved E-2 on 2026-12-22 20:53 +07:00. The file header still says PROPOSED, because the approved bytes are frozen |
| `PM_DECISION_RECORD_G2_PENDING_ITEMS_2026-12-22.md` | `9d1c9693f1c19a501a13d8c19f2a9b9a3d04f2bdab35e9aadb5d18a6464a5738` | Record of the PM decisions received 2026-12-22 20:53 +07:00. The decisions came as chat text, so the hash does not prove the original text. Contains a personal name; not for publication |
| `PM_DECISION_RECORD_G2_APPROVAL_2026-12-22.md` | `e9a18606c369cff5b0143a29359ed7032580f897d7830d0177ce8746b27a6322` | Record of the PM decision received 2026-12-22 21:00 +07:00: G2 approved, operator attestation waived. It came as chat text |
| `PM_DECISION_RECORD_START_INSTRUCTIONS_2026-12-22.md` | `5d6da62382587c9e95cee5d7a4ee59c966f2367714cb144e84b0c8f241f5d173` | Record of the PM instruction received 2026-12-22 21:16 +07:00: start of I01a, A01 and A03-MSR. It came as chat text |
| `PM_DECISION_RECORD_I01A_ACCEPTANCE_2026-12-22.md` | `b8435423d625be07ba72c4081ea640f8b81a37741a5f8751bcf53a60cb8c022f` | Record of the PM decision received 2026-12-22 about 22:31 +07:00: I01a accepted for unit/contract scope. It came as a form answer in chat |
| `wp-reports/WP_I01a.md` | `45ce032598a8dc2e94b5b2a185603dc59599068f2fa4738e9ead6edb6b2265ca` | Work package report for I01a |
| `wp-reports/WP_A01.md` | `c0977f3163b1fbb439c88f49c50a47df7fa1e22b7b3ae490193bc141c2f34341` | Work package report for A01 |
| `wp-reports/WP_A03-MSR.md` | `1d6b025a05277ba157e9e307a5fb4995401c6e09276c893a7c13715aea1d9f36` | Work package report for A03-MSR |
| `evidence/wp-i01a/red.log` | `d2a0124efa9edf1bed6fb0439789b548579b4fbef3ed3fcb72a86ce710068c18` | I01a tests before the fix |
| `evidence/wp-i01a/final-full-run-1.log` | `fa1414fe77e5be251d27ad6acfb9ab92921e231e8404fd6727b5fadae69f8a80` | I01a, `8a2d07e`: 121 tests, OK |
| `evidence/wp-i01a/final-full-run-2.log` | `8c98966e12dc247ec81cbf05695c73607eddcca1fccfa0b92fa0fe01b2a14f31` | I01a, `8a2d07e`, second run: 121 tests, OK |
| `evidence/wp-a01/red.log` | `3ba0be4bde3502fc128ce14e5d59de0ed42e448883c1cbcf4235f6b9890f247e` | A01 tests before the fix |
| `evidence/wp-a01/final-full-run-1.log` | `46aa35d50828858943a0f5abe28cfe16ef0f1fbd3e7d9f625f8cb47d9cc90f2e` | A01, `6a18e9f`: 125 tests, OK |
| `evidence/wp-a03/red.log` | `9aad0560875ea3a7deeeb64025bd79ed925a798ed30e35fd77d00567a3f99b04` | A03-MSR tests before the fix |
| `evidence/wp-a03/final-full-run-1.log` | `62bed5c7e407bc567cda4e4642496bb949a47b28e12943c3e93c3622695dd804` | A03-MSR, `5aa7356`: 129 tests, OK |
| `evidence/wp-a03/ci-unit-tests-5aa7356.log` | `0019bcdd4441b6120f820bf7ffa8ead4bc4c29dd61c149be8a73d957aad66e61` | A03-MSR, CI on Python 3.11 with torch 2.16.0+cpu: 129 tests, OK |
| `evidence/main-4acb9ce/unit.log` | `41d9317564a8c6c1f72b51f19d13358a061e9b635adcdee6f85c4b88e943969e` | `main` after all merges, `4acb9ce`: 159 tests, OK |
| `PM_DECISION_RECORD_START_B01_B05_2026-12-22.md` | `926a557da802259b4e4e3a3a29347925f7faafc669a1fb5e6fc0372c10a0b348` | Record of the PM decision received 2026-12-22 22:51 +07:00: start of B01 and B05, scope of A01, acceptance of A03-MSR at unit level, PR #10. It came as chat text |
| `wp-reports/WP_B01.md` | `27b9334e6da3798adc2b8ecc347cabe84f2a806fc20aaf2ce9bd8c02d7ffc011` | Work package report for B01 (PR #20) |
| `wp-reports/WP_B05.md` | `86443e9640c0bd70af577f8928514c1306a1dc9729ab795bca895f99ef15469a` | Work package report for B05 (PR #21) |
| `wp-reports/WP_A01_REMAINDER.md` | `db4cfb41301cfc4b8983cb0e398e3054e93b01ccfaafbe14023acf1dd8e4469f` | Work package report for the rest of A01 (PR #22) |
| `evidence/wp-b01/red.log` | `bdd2dc761d9fcd4b99b5009706af8e688b578c84b57647038af9e6af5e6178b3` | B01 tests on the unchanged `main.go` |
| `evidence/wp-b01/green.log` | `849c73e79aaf35ae927ebf4f6beec5cc85622f32349a2e77db0eb86772023391` | B01, `62f3449`: both Go packages, OK |
| `evidence/wp-b05/red-python.log` | `5021dc19c51cee2a045581fa604ad453b496b0365c6348b7fd00e315139aad74` | B05 Python tests before the change |
| `evidence/wp-b05/red-9be8404.log` | `256f86c1891a17febc6ec00f8ffd3a2d21538038ffa7d6ee9bea42bd0e64ed3f` | B05 vectors against `merkle.py` of `9be8404` |
| `evidence/wp-b05/review-red.log` | `eb1aee74b668f52cc871695430dbd6cfe02ecc3ae241cde2423aa11958494e4c` | B05 tests for the review findings, before the fix |
| `evidence/wp-b05/green-python.log` | `49f58e17be62e5b199971db8057884fb4d9fb6c05e4c1acf4f47fa974f21531b` | B05, `3e9f9f0`: 181 Python tests, OK |
| `evidence/wp-b05/green-go.log` | `e0fd3d9f8b0e1e7ab75380fc8b774e9332edc32a3cb7eb24645dda180ebf6c57` | B05, `3e9f9f0`: Go package `merkle`, OK |
| `evidence/wp-a01/remainder-red.log` | `79a5fb7e8843d3b40885baafdb8682613a7a180968aea3a9ccbf8a4b6a9321c9` | A01, T-FC-06 and T-LS-07 before the change |
| `evidence/wp-a01/remainder-green.log` | `90400d39219b2b798c3788a95a8d3f0da4a24b2c8ce1c287c6ab04cc6084184d` | A01, `de0eec3`: 165 tests, OK; T-FC-06 grep without a match |
| `evidence/combined-b01-b05-a01/unit.log` | `679ea017cfed7c4dedbbad1bb83fe8d67dcaa352e1b9612228665776689a1850` | B01, B05 and A01 merged in a scratch clone: Go OK, Python OK. Not a published commit |
| `evidence/combined-b01-b05-a01/export.json` | `01f263e0a20e93a01f772d3795044fa1cd13d5dc1fb7be034f04692fe65f7fd8` | Ledger export written from the state of the Go fake stub (synthetic); input of the reconcile check |
| `evidence/combined-b01-b05-a01/report.json` | `6a6ed74f1e3bc5911603186016df6d1c68a31aff2b2353a348ee92cde36c6cc7` | Report of the reconcile tool for that export: CLEAN. Not Fabric evidence |
| `reviews-2026-12-22/AGENT_R_B01_REVIEW.md` | `fc0653afcca367dfe152afa38694f0e1e59a63f9d0144459de929d22f72e3a72` | Independent review of B01: PASS WITH CONDITIONS, then PASS on `62f3449`. Transcribed by the session that wrote the code. Not an acceptance |
| `reviews-2026-12-22/AGENT_S_B05_REVIEW.md` | `393c688dbcdb5b10d0b3035ca07a1453c19ac3b722dea0fbe1ee84640539410c` | Independent review of B05: FAIL, then PASS on `1ccc3cc`; the last commit `3e9f9f0` was checked later (`LAST_COMMIT_CHECKS_B05_A01.md`). Transcribed by the session that wrote the code. Not an acceptance |
| `reviews-2026-12-22/AGENT_Q_A01_REMAINDER_REVIEW.md` | `ec57b33b9d033e6368f70358fcaa5864ba1ca1be979b565edfff965f480163d4` | Independent security review of the rest of A01: PASS WITH CONDITIONS on `08ed882`; the last commit `de0eec3` was not reviewed. Transcribed by the session that wrote the code. Not an acceptance |
| `PM_DECISION_RECORD_CSV_NO_OVERWRITE_2026-12-22.md` | `3bf41e551a2a1b1541973d45742148269e0cf7433435880ee4889ec062a9770f` | Record of the PM decision received 2026-12-22 23:22 +07:00: `predict.py --csv` refuses an existing target; A01 scope. It came as chat text |
| `wp-reports/WP_A01_CSV.md` | `16188af056f71f46d05468963c52d96fc8f09ca125908c98c7b47e948c7a20b5` | Work package report for this A01 follow-up (PR #23) |
| `evidence/wp-a01/csv-refuse-red.log` | `6b26d1b9215319578111ea976a17955df1e6318d452705bc492d287bc26e946e` | The new tests before the change |
| `evidence/wp-a01/csv-refuse-review-red.log` | `2d39aa04c4840e114620dc8ea9161353129aaf0c2588ff34d43b2f9ff5ced1f3` | Tests for the review findings, before the fix |
| `evidence/wp-a01/csv-refuse-green.log` | `54d38f36558584d8ea3ac6d546b107d4f481852a26841858c5e121cdc9ef54b9` | PR #23, `14f7a2d`: 189 tests, OK |
| `evidence/main-d5a2bee/unit.log` | `d797d685de133820b07e21ef41748ebfa92c08776eec8a2459b4e971b2cf29f3` | `main` after the merge of PR #19 to #22, `d5a2bee`: 187 Python tests OK, Go OK |
| `reviews-2026-12-22/AGENT_Q_A01_CSV_REVIEW.md` | `1ca5006dcb33e02cee66d15f63c80d7d57728d779e69b8e2b5d2e98e224335b6` | Independent review of the `--csv` change: PASS on `dd03d37`; the last commit `14f7a2d` was checked later (`LAST_COMMIT_CHECKS_B05_A01.md`). Transcribed by the session that wrote the code. Not an acceptance |
| `PM_DECISION_RECORD_START_B03-FC_2026-12-23.md` | `e5fd8e0f681dafe7576ee63ca2800aeac60704eb6d3f7cb0a482f2e9140efd28` | Record of the PM instruction received 2026-12-23 00:07 +07:00: start of B03-FC. It came as chat text |
| `B03_RESTORATION_NOTE_2026-12-23.md` | `a4f43684f9b10688b32ac10d94c6c8c1fff3b1140ee72cbf2e9280d435760f3c` | What B03 must restore: function bodies and original test assertions. It authorises nothing |
| `wp-reports/WP_B03-FC.md` | `b6d99b3d93a5fd3eb90f5b7fe38e115f52f91bca2ae23fb5a3ff657db9b1d944` | Work package report for B03-FC (PR #25) |
| `evidence/wp-b03-fc/red.log` | `2879dc3443e17470c2eb0628f0f1eb76e1c1ddd222fe988c6511734b31e7af98` | B03-FC tests on the unchanged `main.go` |
| `evidence/wp-b03-fc/green.log` | `c5f2ab8ea5916731f4b22b7b7d40f5a9504633c4fd9b9d4d4701333281d7c4b6` | B03-FC, `ca23ba5`: both Go packages OK, 189 Python tests OK |
| `evidence/wp-b03-fc/green-cfc3280.log` | `91aa2c927c02814a6814d9a8a109dd64e9d20340759c7882a9368fecebf26455` | B03-FC, `cfc3280`: both Go packages OK, 189 Python tests OK. Published before as `green.log` |
| `evidence/wp-b03-fc/ci-chaincode-tests-cfc3280.log` | `ebaa1af36aabece4ed61ba48ff235d30747b716d6a63a279bfae66e177d0533b` | B03-FC, CI job `chaincode-tests` on `cfc3280`, Go 1.21.0: OK |
| `evidence/wp-b03-fc/ci-unit-tests-cfc3280.log` | `7671a3575acfaf632e56c54234db64fb59933beab2d47edd3fb1594cafe973dc` | B03-FC, CI job `unit-tests` on `cfc3280`, Python 3.11: 189 tests, OK |
| `evidence/main-a07ac85/unit.log` | `69cbe6a1bbcb4c88a97d09eadee332fc06ada8ae2abfe0d14df7c2e6b955c3cc` | `main` after the merge of PR #23 and #24, `a07ac85`: 189 Python tests OK, Go OK |
| `reviews-2026-12-22/AGENT_R_B03-FC_REVIEW.md` | `187f879e867f836dafa598d8b8a1beb09222b322b819452e5c7f8ad52317b539` | Independent review of B03-FC: PASS WITH CONDITIONS, then PASS on `cfc3280`; text change `58b6af6` PASS WITH CONDITIONS, corrected in `ca23ba5`. Transcribed by the session that wrote the code. Not an acceptance |
| `reviews-2026-12-22/LAST_COMMIT_CHECKS_B05_A01.md` | `6e5d08f231bed16461f4f07a65580946b33a7c96208673a38ed776759fb842da` | Checks of the last commits of B05 (`3e9f9f0`) and A01 (`14f7a2d`): PASS. Transcribed by the session that wrote the code. Not an acceptance |
| `PM_DECISION_RECORD_B03-FC_TEXT_AND_ACCEPTANCE_2026-12-23.md` | `e27bca9e28be51773c2517eed6b6d3e1ea8e6f1696f852512d85d14b20b34369` | Record of the PM decision received 2026-12-23 00:34 +07:00: B03-FC texts, acceptance after the merge, B04-FC preparation, A02 blocked, branch protection. It came as chat text |
| `B04-FC_PREPARATION_NOTE_2026-12-23.md` | `bcc7662784bfffba867f236384911a6bb74832ab54bee0c175c1c5271e4ba9a3` | Test plan for B04-FC. No code; not a start instruction |
| `evidence/wp-b03-fc/ci-chaincode-tests-ca23ba5.log` | `500d3fbedcb1ab12948743da5a8ea642500c6da178bd495bb387706fbd5c3e46` | B03-FC, CI job `chaincode-tests` on `ca23ba5`, Go 1.21.0: OK |
| `evidence/wp-b03-fc/ci-unit-tests-ca23ba5.log` | `711cfbb7c6b74dfe14f6337bdc5ef134512684168f8455c863b2375403b2f4cf` | B03-FC, CI job `unit-tests` on `ca23ba5`, Python 3.11: 189 tests, OK |
| `PM_DECISION_RECORD_START_B04-FC_2026-12-23.md` | `98bcdcfa99d49c4140c1b86e0eff2a6ec882b944351da72fb23c68d513f965ad` | Record of the PM instruction received 2026-12-23 02:27 +07:00: start of B04-FC, no branch protection. It came as chat text |
| `PM_DECISION_RECORD_ACCEPT_B05_B01_B03-FC_START_I01b_2026-12-23.md` | `432f1f207d2e6e11cc881a61b35b0663e6fb6ce567b919bbaf1b0e5e3f595972` | Record of the PM decision received 2026-12-23 13:06 +07:00: acceptance of B05, B01 and B03-FC at unit level, B04-FC and B03-FC texts, start of I01b, no branch protection. It came as chat text |
| `evidence/main-ee540ba/unit.log` | `3bb7057aa2f4654c6494052e099bbf662d2c320344c3ebefbd1cc935b3a8ea5a` | `main` `ee540ba`, the commit of the acceptance: 189 Python tests OK, Go OK |
| `evidence/main-ee540ba/ci-unit-tests.log` | `bdb00c8add43f1d450628fca339f28f38f89de9c1ef4597c981e67b195a7890d` | CI job `unit-tests` on `ee540ba`: 189 tests, OK |
| `evidence/main-ee540ba/ci-chaincode-tests.log` | `619c72e70332d6475a8ffa22dfbca65816cb03ef9baead73d663f2acacd42cfe` | CI job `chaincode-tests` on `ee540ba`: OK |
| `wp-reports/WP_B04-FC.md` | `6e9644bacafb65841c8460642a3f62bbc596d5a371def79cff957247224c3328` | Work package report for B04-FC (PR #27 and #29) |
| `evidence/wp-b04-fc/green-7c48cba.log` | `7bba2f02b1beb42c0b0561fd3327abcb53019429d8a792f2bc19a3aa626e1459` | B04-FC, `7c48cba`: both Go packages OK |
| `evidence/wp-b04-fc/mutants.log` | `a6b1bbff816c5489c46af3681b9a104fac6874b2d8cf68fa971d31bbed52cb03` | B04-FC: 30 changes to `main.go`, each one makes a test fail |
| `evidence/wp-b04-fc/ci-chaincode-tests-7c48cba.log` | `5f85d1612738eae0d5f1424f689ea3365744be671710c053554232bdeb5c7c53` | B04-FC, CI job `chaincode-tests` on `7c48cba`: OK |
| `evidence/wp-b04-fc/ci-unit-tests-7c48cba.log` | `6992c9f298c467437f81c42dc69b3562a477da01c0707d14e344d657fd577cd3` | B04-FC, CI job `unit-tests` on `7c48cba`: 189 tests, OK |
| `reviews-2026-12-22/AGENT_R_B04-FC_REVIEW.md` | `4372dcf33af4804cbae2fb4c8676894042383b812fdb7fe018931c78d297c17a` | Independent review of B04-FC: PASS WITH CONDITIONS, then PASS on `7c48cba`. Transcribed by the session that wrote the code. Not an acceptance |
| `wp-reports/WP_I01b.md` | `505a648223f25acf72a096c80a163c65861498f7cec9780d26ce27e1167ffaab` | Work package report for I01b (PR #28) |
| `evidence/wp-i01b/green-69a1ae8.log` | `379506365cb633d2998864339f5064eb0b01f30545cf01dd20d91b912faf69f8` | I01b, `69a1ae8`: Go OK, 189 Python tests OK |
| `evidence/wp-i01b/mutants-69a1ae8.log` | `59116989ea5bf3469b14384fea9e1799713975d3394164e12ac43f75b4d42b8e` | I01b, `69a1ae8`: 23 changes to the schema, the chaincode, the Merkle code and the test validator; a test fails for each one except one equivalent change |
| `evidence/wp-i01b/ci-chaincode-tests-69a1ae8.log` | `376c7c33c2b75f9e4486c5512dea34f3c283fb47141d465441dfd979230e3d5f` | I01b, CI job `chaincode-tests` on `69a1ae8`: OK |
| `evidence/wp-i01b/ci-unit-tests-69a1ae8.log` | `78f74f087d93a80d8f2c71b87e61aceb48e2fcfdec2eb85a43921a6fb5c6ee22` | I01b, CI job `unit-tests` on `69a1ae8`: 189 tests, OK |
| `evidence/main-718e4bd/unit.log` | `0f8b828d9a99e51574e7c47a2ad8f921dedb10329af4f68c337bf0e4bb17aacc` | `main` after the merge of PR #25 to #27, `718e4bd`: 189 Python tests OK, Go OK |
| `evidence/main-718e4bd/ci-chaincode-tests.log` | `fc0482fcd610eb703d73041b1c67652b69804d9f9ec3536dabbf76d38b23cc29` | CI job `chaincode-tests` on `718e4bd`: OK |
| `evidence/main-718e4bd/ci-unit-tests.log` | `d0bd0fbfce4fdbd2f5666e527fa541c55b957da01551211e7961bc3b0bb0b87e` | CI job `unit-tests` on `718e4bd`: 189 tests, OK |
| `reviews-2026-12-22/AGENT_R_I01b_REVIEW.md` | `e7b395d54cd5292e0a89025c97e56d652b41107af91234e0720a83d15b82eff6` | Independent review: I01b PASS WITH CONDITIONS, then PASS on `69a1ae8`; B04-FC text PASS WITH CONDITIONS, then PASS on `1c0b9d2`; `docs/stride.md` text PASS on `66af2b9`. Transcribed by the session that wrote the code. Not an acceptance |
| `reviews-2026-12-22/AGENT_O_ACCEPTANCE_B05_B01_B03-FC_DELTA_REVIEW.md` | `3261085503176c50472c99fa345cee861972cc1e5fa2153d7174853f55782c56` | Independent delta review of the update for the PM decisions of 2026-12-23 02:27 and 13:06: PASS WITH CONDITIONS; its eight findings were corrected |
| `PM_DECISION_RECORD_PR28-31_B04-FC_I01b_2026-12-23.md` | `1fa026ddf5be955c26fe0677c6a9a03eebb574824683581ad296ba9981713e6e` | Record of the PM decision received 2026-12-23 13:22 +07:00: PR #29, conditional acceptance of B04-FC and I01b, PD-05 without legal conclusion; with the merges and tests that followed. It came as chat text |
| `PM_DECISION_RECORD_ACCEPT_B04-FC_I01b_PD-05a_2026-12-23.md` | `b548cf19c2b4ee97c1d822e24add5d38bff23f1c621af1b0f9944c9dde8e306a` | Record of the PM decisions received 2026-12-23 13:26 and 13:27 +07:00: acceptance of B04-FC and I01b, one GitHub account, PD-05 option (a). They came as chat text |
| `evidence/main-17dbe63/unit.log` | `b44fd1fdafdc269610345e1fcde6f85577b75ea26a30a3ee18f23a76a98a30e4` | `main` `17dbe63`, the commit of the acceptance: 189 Python tests OK, Go OK |
| `evidence/main-17dbe63/ci-chaincode-tests.log` | `90988b15d5a030c5be35048e6fe78db5e80bf83906abaf027d9352ca55671c9a` | CI job `chaincode-tests` on `17dbe63`: OK |
| `evidence/main-17dbe63/ci-unit-tests.log` | `7d07a140c92c40842cf45e41650ed13b307f68c98c711bd6ee4579478024ff9f` | CI job `unit-tests` on `17dbe63`: 189 tests, OK |
| `wp-reports/WP_B04-FC_r2.md` | `2f07b418b2c78fcd91f07339d597cf9cd00a1f822f45ec953161bd03bd8f7b83` | Work package report for B04-FC, revision 2: the endorsement risk as recorded by the PM |
| `reviews-2026-12-22/AGENT_O_PR31_FINAL_DELTA_REVIEW.md` | `0cdc1c1cb3dea04a31fce9900b74a47d2fc3dfa3986a7c389fc50b72b2df7cd2` | Independent delta review of the corrected commit `ddca0f4` (PR #31): PASS for merging |
| `reviews-2026-12-22/AGENT_O_ACCEPTANCE_B04-FC_I01b_DELTA_REVIEW.md` | `b6c1c9b9eb404289423fd52c5ac823b7d602060e05c373db55d417d5b3a23b32` | Independent delta review of the update for the PM decisions of 2026-12-23 13:22, 13:26 and 13:27: PASS WITH CONDITIONS; its five findings were corrected |
| `PM_DECISION_RECORD_START_A02_SYNTHETIC_PD-09_2026-12-23.md` | `482ebff2a3ad2ed5345e29e245c83c55f5ccafc4f406d908d331100345036940` | Record of the PM decision received 2026-12-23 13:36 +07:00: start of A02 on synthetic data, PD-09 brief, one account for PR #25 to #27. It came as chat text |
| `PM_DECISION_RECORD_ACCEPT_A02_A01_PD-09B_CONFIG_2026-12-23.md` | `5b26d2a1a4b42ad3fb8d8b95a6a25275034ab9cfffac17bab32f7f6d3d1af744` | Record of the PM decision received 2026-12-23 19:39 +07:00: conditional acceptance of A02 and A01, PD-09 option B, `data.origin`, no training, key folder; with the merge and tests that followed. It came as chat text |
| `PD-09_OPTIONS_BRIEF_2026-12-23.md` | `0d0ef1f0041ae52299ddc1a0dc42cc6be9dc240900949e529adbca19d296842c` | Options for PD-09 with advantages and risks (Vietnamese) |
| `wp-reports/WP_A02.md` | `be32c7189315bda04f32ef8d948a9355cb1dbe9b4d43d4e8f2b8b427f77b6dcf` | Work package report for A02 (PR #33). Wrong for T-XA-13 and A-AC-02, see `WP_A02_r3.md` |
| `reviews-2026-12-22/AGENT_Q_A02_REVIEW.md` | `31e7bddaf7ffea59f8a870a17a6a4b4e48fef650803c9f48153cfd5dfb3d5d2f` | Independent security review of A02 in four rounds: FAIL, FAIL, PASS WITH CONDITIONS, then PASS on `0acaa77`. That PASS was wrong for T-XA-13, as the same reviewer later stated (`AGENT_Q_A02_XA13_REVIEW.md`). Transcribed by the session that wrote the code. Not an acceptance |
| `evidence/wp-a02/red.log` | `2adb5e4ad6f775f2c536bbf5661f09f0e11a6670f0ff301a1190fd4cf9921727` | A02: defects measured on the old code, and the new tests failing before each correction |
| `evidence/wp-a02/green-0acaa77.log` | `6d06f0ef98ee189fdc83070ccb263a39d9256ff6cc639029e8d6c958d0bd76d6` | A02, `0acaa77`: 248 Python tests OK |
| `evidence/wp-a02/mutants-0acaa77.log` | `cc8c8a9bd1791c9de413419ffbbe4d1035175818104e5784b891abfd1bf5e4b0` | A02: 44 changes to the key-custody code; a test fails for 43; one survives, and the log gives no explanation |
| `evidence/wp-a02/mutants-f5cbb3a.log` | `096acc31234d01b964095b3aa4ec9a527e63188da35c91adbfdb0e71897162ba` | A02: changes to all changed files; the two survivors are equivalent |
| `evidence/wp-a02/artifact-inventory.txt` | `73288ede3335c9ecf83c70effe022ea46792d2974adf3f5d511ef5303cd52469` | A02: every produced file with its class and fields (fake run) |
| `evidence/wp-a02/pairwise-report.txt` | `0ac3902e87452e0fdf76a218d7c256a2d7fa93d0ac2cb664c3c88507a5313608` | A02: order and join report (fake run). Not evidence of ballot secrecy |
| `evidence/wp-a02/verification-sample.json` | `3bf2e30232eacf8c71311629328def6326cda5d9b43810e2a1f3c61d6c76bd1f` | A02: sample verification report and manifest excerpt (fake run) |
| `evidence/wp-a02/ci-unit-tests-0acaa77.log` | `9555cc42f06923ce65615cfdaa08174d31cb676fcb813ac638f6b2e33f5533dc` | A02, CI job `unit-tests` on `0acaa77`: 248 tests, OK |
| `evidence/wp-a02/ci-chaincode-tests-0acaa77.log` | `88926681dd6dcc1da721a112caf5f4efc71c7a49c9d5dfe0b003e5fca8a6e67d` | A02, CI job `chaincode-tests` on `0acaa77`: OK |
| `evidence/main-25451b9/unit.log` | `86198a2a65596965d60cae4ed96fedddfdf2ff17b235569883c31e5301fc4f99` | `main` `25451b9`, the commit of the acceptance: 248 Python tests OK, Go OK |
| `evidence/main-25451b9/ci-unit-tests.log` | `d421cfa9eb316de01d20f71b034d0dc0af954c6f75c417951cb18a3ca9ddba58` | CI job `unit-tests` on `25451b9`: 248 tests, OK |
| `evidence/main-25451b9/ci-chaincode-tests.log` | `73542a467e4e0831e1721eac77a39a27832a20cc6a365513d7b447dae6b10520` | CI job `chaincode-tests` on `25451b9`: OK |
| `evidence/config-origin/red.log` | `35c37d654113a3a5ed53641f7d3f146f4b9c9f243dfbe15a8cb5e44da31e4aa2` | `data.origin`: the new test fails without the line |
| `evidence/config-origin/green-63221da.log` | `bd8e0b5d6990b93e47ee57b5607775998e67a6a8a9a2444f4cfcde4da49918fb` | `data.origin`, `63221da`: 249 Python tests OK |
| `evidence/pd09/t-sec-08-a26d286.log` | `bdf4147e22bf46783b1b9c1678e7b9cb1c0ba7b5bdf4312c5c656baa72b72ef0` | PD-09 option B, `a26d286`: static check of the tracked files. Not the T-SEC-08 run on the release commit |
| `reviews-2026-12-22/AGENT_Q_CONFIG_PD-09_REVIEW.md` | `b20b627cc13d34dbdfe625f239d07fb61c7dc17c44fba187cc1a0032bbc9cfff` | Independent review of PR #34 and #35. Not an acceptance |
| `reviews-2026-12-22/AGENT_O_PR32_FINAL_DELTA_REVIEW.md` | `aa0d2d95f4444a63c05f02adf0a617097d966d5df69643d3a8c1ff74eb5f93b0` | Independent delta review of the corrected commit `c9b52f0` (PR #32): PASS for merging |
| `evidence/wp-a02/mutants-3fb4ca2.log` | `b321c0e8b2eab4a30f9e5b1eb8059affbe43e9e1714484908c4a74b5c22e040c` | A02: first run on `3fb4ca2`, 56 of 59 changes make a test fail; explains the survivors |
| `reviews-2026-12-22/AGENT_O_ACCEPTANCE_A02_A01_DELTA_REVIEW.md` | `54662d62d4db8a75908f9c74bc2bd84e2730b8b08603ccf874ff207ffa88f98b` | Independent delta review of the update for the PM decisions of 2026-12-23 13:36 and 19:39: PASS WITH CONDITIONS; its nine findings were corrected |
| `evidence/config-origin/ci-unit-tests-63221da.log` | `ab3a15def03ee79c3f91d572f98f53eee3a9ec42eb2975b5d315734f8e09ecc7` | CI of PR #34, first run: one A02 test fails by chance |
| `evidence/config-origin/ci-unit-tests-63221da-attempt2.log` | `8d37cc0957ac7ae7a4f8e080849f2262b0c26d3a7ab4e89b05d30cf99fb73d91` | CI of PR #34, second run of the same commit: 249 tests OK |
| `evidence/a02-flaky-test/red.log` | `fbbb6fa8d8554516a07d17f45af004c5ba5afb991d97fb27b61e02f9829baa18` | The same failure reproduced with a fixed clock |
| `evidence/a02-flaky-test/green-final.log` | `c54cc6801e72575c26e00ef9f726d26410020ddc91a543a21033165f87670c4e` | PR #36 (`c8f2a1f`): OK with the fixed clock; full suite 248 tests OK |
| `evidence/a02-flaky-test/leak-in-time.log` | `6e287d66dc0a874d22b47703f2f601bc6c65219e08e919f8ff6a863c43b391ba` | PR #36: the tests still fail when a confidence is written in the time field |
| `reviews-2026-12-22/AGENT_S_A02_FALSE_MATCH_REVIEW.md` | `f8e8425c7500d1224ebff991a1654f975464e37e40ded8f9552b68b2db324d13` | Independent review of the test correction (`1d9d740`): PASS WITH CONDITIONS; its one condition (F1) was corrected in `c8f2a1f`, which Agent S did not review again; F2 (INFO) needs no action |
| `PM_DECISION_RECORD_START_I02_SYNTHETIC_2026-12-23.md` | `c55bb3e5692eae3031813c341803877bd50afd8a3011a11e32bafcef6f12fb03` | Record of the PM instruction received 2026-12-23 20:42 +07:00: start of I02 on synthetic data. It came as chat text; its item 1 was not received |
| `PM_DECISION_RECORD_PREDICT_CONSOLE_OPTION_A_2026-12-23.md` | `558337a6b16205f24925f1c92338b927ad7aa0b9007089fbbcb9c5f9e21c8918` | Record of the PM decision received 2026-12-23 22:14 +07:00: console of `predict.py`, option (a) for synthetic data only. It came as chat text |
| `wp-reports/WP_A02_r2.md` | `62b5dbf9c7f98476f665e19950609328988c794cc9c661c7462a8ae430383d8e` | Corrected work package report for A02: T-XA-13 was not met on `0acaa77`. Replaced by `WP_A02_r3.md` |
| `evidence/wp-a02-xa13/red.log` | `7f210c158391e784660237a5b9d6e85188da8e3af50f429469d2ac83041f95cb` | T-XA-13: the new test fails on the old `predict.py` |
| `evidence/wp-a02-xa13/green-9a04f44.log` | `e0977f002bec8a44506fb470d0c09f3a2f6dbaea9b0a22dc4c4e0eb8dc50d8d6` | PR #38, `9a04f44`: 252 Python tests OK |
| `evidence/wp-a02-xa13/mutants.log` | `b0c67d10ef426cf95f438d09e8ecf6b5bbbb86f16bd41f07f2f5125625f0d31d` | PR #38: four leaks put in on purpose, all found |
| `reviews-2026-12-22/AGENT_Q_A02_XA13_REVIEW.md` | `a09aaab560e125ed6d91425fbc92ceb0fa2b5de27790584390bd150e49404949` | Independent review of PR #38 (first commit): PASS WITH CONDITIONS. States that the earlier PASS of A02 missed this defect |
| `evidence/main-e849302/unit.log` | `e993e6c8b51cf4d23341c072972d40b71683bd016ab21f0d029ea1ca5b013728` | `main` `e849302`: 249 Python tests OK |
| `evidence/main-e849302/ci-unit-tests.log` | `30697c0560e432ed5e06029bb603fc34382e858a8852e0d735136a9c0873aea8` | CI job `unit-tests` on `e849302`: 249 tests, OK |
| `evidence/main-e849302/ci-chaincode-tests.log` | `7af6bc4d0862b037796e7d13a0082006973e16d2960e8bfab6aab045bf283769` | CI job `chaincode-tests` on `e849302`: OK |
| `evidence/main-2ba1c1a/ci-unit-tests.log` | `359f6e6051d1c00386158ecd02b2428f06bec138d8f41128dd6c35bc3807a456` | CI job `unit-tests` on `2ba1c1a`: 252 tests, OK |
| `evidence/main-2ba1c1a/ci-chaincode-tests.log` | `fc470853b5be595fe7a46ec2af1c437cd63451e508c01d8bd4a6470cabe231e3` | CI job `chaincode-tests` on `2ba1c1a`: OK |
| `wp-reports/WP_I02.md` | `12efdc3ee7b5fd0ed1d2509c94a44d0ed13ffe4a488e8671dbfe1e7d10182c72` | Work package report for I02 (PR #39) |
| `evidence/wp-i02/run-c0010c8/index.md` | `534850ccf1e659ea8a9813e88647c7844bf7aa0dbdb7462d67d22d0365af2d16` | I02, `c0010c8`: result of every release-scope test. Same text as `docs/evidence/I02_evidence_index.md` |
| `evidence/wp-i02/run-c0010c8/python.log` | `7f8d8ab4602c5b8b82700d0112e427373eb4cebd26fb76d9f1350cdb65f2569a` | I02, `c0010c8`: 252 Python tests OK |
| `evidence/wp-i02/run-c0010c8/go.log` | `2379c3dc90f78eebcf1375007c4ba9b846f46a9724630065212a27e1b54c50fb` | I02, `c0010c8`: Go tests OK (local replacement of `go.mod`) |
| `evidence/wp-i02/run-c0010c8/tracked-files.log` | `6f03daf1d216dd1fda4e5034699ad913f6537fed6f39160441c8477a9134b9ad` | I02, `c0010c8`: T-SEC-08 and T-FC-11 checks |
| `evidence/wp-i02/go-local.mod` | `8ec7f9c9dd6a3a27f41f339421b708fb3d4b1bb33cebaab3a1bdf4e7a13b6e2f` | The local replacement of `go.mod` |
| `evidence/wp-i02/runner-negative-2.log` | `3411e3e918d3fda4d55a7c8a381daf2741f8676ffe638aee4770ac8d12446c78` | I02: 18 faults put in on purpose; the runner reports each |
| `reviews-2026-12-22/AGENT_R_I02_REVIEW.md` | `7952bbf810037a348de5e044d330ffe5017e566bff74373a6caa12c8bd2515b3` | Independent review of I02, Go rows: FAIL; its findings were then corrected. Agent R did not check the corrections; Agent S compared them |
| `reviews-2026-12-22/AGENT_S_I02_REVIEW.md` | `a16c588c27ee49c025e5a37a43fc600f053265674af5b1bc55fb0238dcf0e151` | Independent review of I02, runner and Python rows: FAIL; its findings were then corrected |
| `reviews-2026-12-22/AGENT_S_XA13_I02_DELTA_REVIEW.md` | `29de4f87505c4b5cb38c296b5d723f300d2b8f20888d55510df2290ee49e92b2` | Independent delta review of PR #38 (second commit) and of I02 (`224c886`): PASS WITH CONDITIONS for both. The last text change of PR #38 (`9a04f44`) has no recorded review |
| `reviews-2026-12-22/AGENT_O_ACCEPTANCE_A02_A01_FINAL_CHECK.md` | `88c96ecb16704c849e2eba163a238920e0bd848b5043a28e2c04fe6a99d871d6` | Final check of the fourteenth update (`6382640`): PASS for merging |
| `wp-reports/WP_A02_r3.md` | `b6cfac447979d682d4d2918eb201fe1d17e281db93dc30ffdc9e2e7a615f5eaa` | Corrected work package report for A02: A-AC-02 is INCOMPLETE. Replaced by `WP_A02_r4.md` |
| `reviews-2026-12-22/AGENT_S_I02_FINAL_REVIEW.md` | `fdad99a94028e32afc37630aa397ce8e009b053dbdd43a77bfb4eab636e6a543` | Independent final check of I02 on `e87c900`: PASS. Not an acceptance |
| `reviews-2026-12-22/AGENT_O_I02_A02_CORRECTION_DELTA_REVIEW.md` | `4697f799eb404dd0ee73c020f8b1e6da43ef2b94394320cd6f650644ae3f4de3` | Independent delta review of the fifteenth update: FAIL, because A-AC-02 was shown as passed; its nine findings were corrected |
| `PM_DECISION_RECORD_ACCEPT_I02_A02_CORRECTION_START_A06_I03_2026-12-23.md` | `d22a84b43ff8c80581a91f09499a758d234c5d48fbf54f4a89042a1f9f25b350` | Record of the PM decision received 2026-12-23 22:25 +07:00: merge of PR #39 and #40, acceptance of I02, A-AC-02 INCOMPLETE, start of A06 and I03; with the run on `48909f2` that followed. It came as chat text |
| `A06_PD-09_DECISION_RECORD_2026-12-23.md` | `98a1edcfa48d412b4a4a3519cd9f3d47792b0843a7a6b3a68c20877f2a7b23a9` | A06: decision record for PD-09 (risk, options, decision, execution, limits). The quoted chat text approves option B; the PM confirmed the record on 2026-12-24 at 08:30 |
| `evidence/main-48909f2/index.md` | `c9baf394d36bdf82d636cbbe7af6f3d51e669c4250d49911c2319c2d31c07ccc` | I02 repeated on `main` `48909f2`, the commit of the acceptance: same 130 results |
| `evidence/main-48909f2/python.log` | `cbc85513717998b728bca0765b90f8842c482246cb5d2f1a59253da42a5fa4fd` | `main` `48909f2`: 252 Python tests OK |
| `evidence/main-48909f2/go.log` | `56cf7b6d1bc54adce7e2c6c016001b9115029b0493c5c904c17027d00e6f534a` | `main` `48909f2`: Go tests OK (local replacement of `go.mod`) |
| `evidence/main-48909f2/ci-unit-tests.log` | `5d0f27cf7f7857eb02da0e0ca649fc5738058907657f6fcba54f8d4d9b1ab93b` | CI job `unit-tests` on `48909f2`: 252 tests, OK |
| `evidence/main-48909f2/ci-chaincode-tests.log` | `4a1516a93d7a05a194ac6bebee44f6d2edf7b0733db6fde212a48acbda13e204` | CI job `chaincode-tests` on `48909f2`: OK |
| `reviews-2026-12-22/AGENT_O_I02_A02_CORRECTION_FINAL_CHECK.md` | `3250a4982b3dd73c3aac035ae1438446f5693e0460a4083780afdbcb9751f099` | Final check of the fifteenth update (`1c7e738`): PASS for merging |
| `wp-reports/WP_A02_r4.md` | `a9e012606717e53d109517992797cc189d44ff497a8a02fe2d20500935dded91` | Corrected work package report for A02, current version: A-AC-02 is INCOMPLETE; the decided points are no longer listed as open |
| `wp-reports/WP_I03.md` | `77b777dcc85defc0f8a922400829f95d160c2dc5463e670580b14b8948e6c157` | Work package report for I03, first version. Replaced by `WP_I03_r2.md` |
| `reviews-2026-12-22/AGENT_Q_I03_REVIEW.md` | `339c94e17fe6d889238b78bc61d9430a788a88cf600f0c70a590c7f252ab30d0` | Independent fact check of the I03 draft (`9253bae`): PASS WITH CONDITIONS; its 21 findings were corrected in `6112d42` |
| `reviews-2026-12-22/AGENT_O_A06_I03_DELTA_REVIEW.md` | `7e7c7ea85c45fdceac35902e3672d8472bfe8d83c8ef9e8b64273b283d2d5bb7` | Independent review of the A06 record, the I03 draft and the sixteenth update: PASS WITH CONDITIONS for each; its findings were corrected |
| `wp-reports/WP_I03_r2.md` | `8c3d4ef45d70213d4b1d48fcd703f37ca0a1b781c96e601ee6891e9bb50a9255` | Work package report for I03, current version (`bbad6bb`). A-AC-21 is INCOMPLETE |
| `evidence/wp-i03/unit-bbad6bb.log` | `27b32e1c9952c081c816d70c05acabdde227d1fdfc08b397865c17b2734f55b8` | I03, `bbad6bb`: 252 Python tests OK |
| `reviews-2026-12-22/AGENT_Q_I03_FINAL_CHECK.md` | `80a82d6c1ef64188a1a250be78f3f0548e3410322d51f868af56ca73b4d493ad` | Final fact check of the I03 draft (`6112d42`): PASS with one condition, the merge order |
| `reviews-2026-12-22/AGENT_O_A06_I03_FINAL_CHECK.md` | `86587250b64a53be700517f9e1334af45ba4a8703ac4dff21bec5ca2b882954e` | Final check of the A06 record, the I03 draft (`6112d42`) and the sixteenth update (`4f82c7d`): PASS; `WP_I03.md` corrected in r2 |
| `evidence/PM_instruction_2026-12-24_0751_orchestrator.txt` | `b0d7b7e9403aa421e60502578244856c6754f04d443d6eaea6d13324981e7fad` | Orchestrator instruction received 2026-12-24 07:51 +07:00: two agents, reserved decisions |
| `evidence/PM_answers_2026-12-24_0830.txt` | `2f0ba863ee30be71a7960bc99d8a62847c3c9c43457ae149f738bdff4e171051` | Copy of the PM answers received 2026-12-24 08:30 +07:00 |
| `PM_DECISION_RECORD_ANSWERS_DECISION_PACKAGE_2026-12-24.md` | `219954508d37c480278321f62f6f5f57851ac3476ba1e24ac956c9a85a49dd90` | Record of those answers and their effect |
| `evidence/PM_instruction_2026-12-24_1034_post_merge.txt` | `1ad3d1985c5b47af30dfe63f1c167402a7a0d807320a68e9289fe981532c09b6` | Copy of the PM instruction received 2026-12-24 10:34 +07:00 |
| `PM_DECISION_RECORD_POST_MERGE_LEDGER_INPUTS_2026-12-24.md` | `1feabc4bb4c312e30ebab542735949f65ba320deab212a0f2e2b17843b93ed1c` | Record of its nine decisions |
| `orchestrator/DECISIONS_2026-12-24.md` | `8a1debc16f6c262585c76b1cc7b58978048dc334ce7d86a1255359c680a3646c` | Technical decisions OD-1 to OD-16 |
| `orchestrator/REVIEWS_2026-12-24.md` | `53803d84bdc7dab808f8985a028d970100e0d94135670e39a3c86b37b8e6f677` | Task reviews by the orchestrator, with the results of the independent reviewers |
| `wp-reports/WP_2026-12-24_A04-R_A05_WP-06A.md` | `bf8653aa203545c8f0b315d568c41d913a5c2017abd5b2dfd48a3ee92f73927e` | Work package report for A04-R, A05 and WP-06A, written before #49 to #51 were merged. Its PASS for A-AC-04 and A-AC-05 is not supported by the text of the criteria |
| `evidence/main-1dcb435/python.log` | `bcc61e912b4183bc0b7772f0989d933c03e655313cd3e7e863296b85e2bace89` | `main` `1dcb435`: Python tests, 281 OK |
| `evidence/main-0ef20ed/index.md` | `4552bddaf5fab9a679cedb3450976b25591915188ffd3640359e61c906d656af` | I02 runner on `main` `0ef20ed`: 121 PASS, 0 FAIL, 9 NOT RUN (synthetic data, fake models) |
| `evidence/main-0ef20ed/python.log` | `7cd19a4da1d410c776ca8b78aeb0644aa6c8c978024537ded5b84ba1bcd4bf07` | `main` `0ef20ed`: 319 Python tests OK |
| `evidence/main-0ef20ed/go.log` | `0a6127dbecba4f42aa26b309f0634a16637a738d2fece954b4a8708becdd0646` | `main` `0ef20ed`: Go tests OK (local replacement of `go.mod`) |
| `evidence/main-0ef20ed/ci-unit-tests.log` | `60118b088790395a4c16862dc1153aa22fbe4b8288dea3cea7435c498ea6b0ae` | CI job `unit-tests` on `0ef20ed` |
| `evidence/main-0ef20ed/ci-chaincode-tests.log` | `0cc18393fcd994c3bded18afec80b9379f1a52cd839e3bca2fd6e71d43c55cdc` | CI job `chaincode-tests` on `0ef20ed` |
| `evidence/main-035ff6a/index.md` | `eec98e6dbca8257ceedd7f0b90ee4088911a76bf737a6a7c2cdd24eed46f07d0` | I02 runner on `main` `035ff6a`: 121 PASS, 0 FAIL, 9 NOT RUN (synthetic data, fake models) |
| `evidence/main-035ff6a/python.log` | `a979c42ad1704b5b8171f8bed47a2d4d7d5ccc7c3fd745704e92360ddd80d2c3` | `main` `035ff6a`: 319 Python tests OK |
| `evidence/main-035ff6a/go.log` | `09734a1a2f59f2068d15ca6acf253eb15893b9a0a002a8e6673ff39a6fd20b4c` | `main` `035ff6a`: Go tests OK (local replacement of `go.mod`) |
| `evidence/main-035ff6a/ci-unit-tests.log` | `f81980bcda55d3d6b46423520cd949aedf7073332473ed0ebc03f515424efcf0` | CI run #125, job `unit-tests` on `035ff6a`: 319 tests, OK |
| `evidence/main-035ff6a/ci-chaincode-tests.log` | `28ffb6f03367eab7223b8c405037a0829d8bddfd77e23931170e79cba8dc087a` | CI run #125, job `chaincode-tests` on `035ff6a`: OK |
| `evidence/main-035ff6a/ci-i02-evidence.log` | `8a79daf35f479ae7e2c90f72f61d73445acd4754ff9dee6f8458aba71f9b878e` | CI run #125, job `i02-evidence` on `035ff6a`: 121 PASS, 0 FAIL, 9 NOT RUN |
| `I01A_ACCEPTANCE_CRITERIA_PROPOSAL_2026-12-22.md` | `0a19515331efc6fa34e935ab0100cb539841c83a5edb066d04c5fd91840f3b79` | I01a acceptance criteria, revision 5. Criteria approved by the PM on 2026-12-22 18:52 +07:00; I01a-AC-11 and the scope changed under the PM decision of 20:53. Results: `wp-reports/WP_I01a.md` |
| `PM_DECISION_RECORD_APPROVAL_PACKAGE_2026-12-22.md` | `52eb687c43f5f6a8e816cf22a85e95e4de4e3a5c3f0d4dc8910108de8323f36b` | Record of the PM decisions received 2026-12-22 20:38 +07:00. The decisions came as chat text, so the hash does not prove the original text. Contains personal names; not for publication |
| `PHASE1_APPROVAL_PACKAGE_2026-12-22.md` | `c7b26fd0ce8137a4f3dc8a084860d5935a7b9d34c0c0d30e72485ed430ad0afd` | Execution plan and approval requests (G2, PD-02 per WP, PR #13, schedule). The PM answered it on 2026-12-22 20:38 +07:00 |
| `reviews-2026-12-22/AGENT_L_SIX_DOCUMENTS_REVIEW.md` | `8eaea117b53a067f1763fd0c03f1288aff902e449c7aa0c187d662a161cf7dab` | Independent review of these six documents: PASS WITH CONDITIONS |
| `reviews-2026-12-22/AGENT_L_DELTA_REVIEW.md` | `fdfeab91e6a44413a02268afcb5f3833230e990a5966a34e20eb0e5e4d28d2a6` | Delta check: the six documents PASS; the approval package PASS WITH CONDITIONS |
| `reviews-2026-12-22/AGENT_M_TEST_ADDENDUM_REVIEW.md` | `661853d5f0eabbcadff8ab0c5780eb2b31d961e926754fd5dad29e92cb13e59e` | Independent review of the test addendum, revision 1: PASS WITH CONDITIONS |
| `reviews-2026-12-22/AGENT_M_ADDENDUM_DELTA.md` | `4a12bd010f618ca0683b9ed76459aaa97a66c3f1beca01a8d0eafc7f32b29f75` | Delta check of revision 2: PASS WITH CONDITIONS |
| `reviews-2026-12-22/AGENT_O_APPROVAL_DECISIONS_REVIEW.md` | `1e74e871f60414e74099e4198adc25d8f356b32d8986fa9ddba999a26c9df825` | Independent review of the update for the PM decisions of 20:38: PASS WITH CONDITIONS |
| `reviews-2026-12-22/AGENT_O_G2_ITEMS_DELTA_REVIEW.md` | `57d9b8a54b903db571043ad177c05a570a0810cffe09143e8032561250ea98d2` | Independent delta review of the update for the PM decisions of 20:53: PASS WITH CONDITIONS |
| `reviews-2026-12-22/AGENT_O_G2_APPROVAL_DELTA_REVIEW.md` | `37d5737240db2b26b89c6dafaf12990e3f9d13c402cb1291a9e1e21cd019aa9a` | Independent delta review of the G2 approval record: PASS WITH CONDITIONS |
| `reviews-2026-12-22/AGENT_O_START_INSTRUCTIONS_DELTA_REVIEW.md` | `230dba9ab31ddde53f376e6c0f80ddefe629a9a535c4edd3910d1337d1668693` | Independent delta review of the start-instruction record: PASS WITH CONDITIONS |
| `reviews-2026-12-22/AGENT_P_I01A_A03_REVIEW.md` | `55a19cfd5bfd9d9f4eafdc1e250c85766c69c8edd4cb40eafda134c9d9647fa8` | Independent review of I01a and A03-MSR: PASS WITH CONDITIONS. Not an acceptance |
| `reviews-2026-12-22/AGENT_P_I01A_A03_DELTA.md` | `12a4119d59fb289d39f37e220003466f08244a5a132ae136ae5a56f10bea5abb` | Delta check of I01a (`8a2d07e`) and A03-MSR (`5aa7356`): PASS WITH CONDITIONS. Not an acceptance |
| `reviews-2026-12-22/AGENT_Q_A01_REVIEW.md` | `ebdd5d17c1d2e19bcd3004404ca2079850d59eaa8c3fbb80f70fbdd090e73c3b` | Independent security review of A01: PASS WITH CONDITIONS. Not an acceptance |
| `reviews-2026-12-22/AGENT_Q_A01_DELTA.md` | `7a36d7b414d655e125c7142effbc85aa93b99af7bd505b864f25f12822ae52cd` | Delta check of A01 (`6a18e9f`): PASS WITH CONDITIONS; T-FC-06 and T-LS-07 NOT MET. Not an acceptance |
| `reviews-2026-12-22/AGENT_O_I01A_ACCEPTANCE_DELTA_REVIEW.md` | `86535dadfd1450a6a43569426081f6fe0d474acecd493876f7432fc29478f265` | Independent delta review of the I01a acceptance record: PASS WITH CONDITIONS |
| `reviews-2026-12-22/AGENT_O_START_B01_B05_DELTA_REVIEW.md` | `6ce8d890288ca40440e97640b1c3f88fdb09e18b53ec471f9ffabd4a7eea5db6` | Independent delta review of the update for the PM decision of 22:51: PASS WITH CONDITIONS |
| `reviews-2026-12-22/AGENT_O_CSV_DECISION_DELTA_REVIEW.md` | `1643bb0154dec7631ce4e9e209426cdea57e3e6980933c0592ca55d361dc4162` | Independent delta review of the update for the PM decision of 23:22: FAIL (A-AC-07 was reported PASS); the four findings were corrected |
| `reviews-2026-12-22/AGENT_O_CSV_DECISION_DELTA_CHECK.md` | `8b4cf7e552a54ad8ecc6887914c572e80de93284a2e779a0cf0f99448289c115` | Delta check of those corrections: PASS |
| `reviews-2026-12-22/AGENT_O_B03-FC_START_DELTA_REVIEW.md` | `76b8058916353cd065f60ed5bba068537ec00e40f2c1b0a44e40f3c199e230d6` | Independent delta review of the update for the start of B03-FC: PASS; its six low findings were corrected |
| `reviews-2026-12-22/AGENT_O_B03-FC_TEXT_DELTA_REVIEW.md` | `1c47de41df6caa96446c5054491d91fdcc9e1ce4eb1a4511d3772bb7d90aeafb` | Independent delta review of the update for the PM decision of 2026-12-23 00:34: PASS WITH CONDITIONS; its five findings were corrected |
| `reviews-2026-12-22/AGENT_N_PR13_AUDIT.md` | `6a85468d72cbeff07f0c5cc0c4f1207e10ccc335cf87edea10578ffa8aa6e3af` | Independent audit of PR #13: I01a, A01 and A02 do not meet their approved criteria |

**Notice, 2026-12-22:** PR #13 merged code labelled I01a, A01, A02 and an opening store to `main` (`844e22d`, 19:31 +07:00). It changes the protected files `main.py` and `src/secrets_store.py`. No G2 approval, PD-02 authorisation, PD-05 legal confirmation or start instruction for it is recorded in these documents. The merge is not an acceptance. **PM decision received 2026-12-22 20:38 +07:00: option K.** The code stayed on `main` as NOT ACCEPTED at that time and was to be corrected through each WP; I01a, A01 and A02 were accepted later, each within its stated limits. This is not a retroactive approval.

Repository (read-only), checked at 2026-12-20T17:50:23+07:00:
- HEAD `9be84046a8b9d8281f5e0f018794a0eeaab150e7` (merge of PR #11). `git diff HEAD --quiet` exits 0.
- `refs/remotes/pr/10` = `6e9bcfa4eba40757d6523c044b045985a42e424e`, unchanged.
- 6 untracked entries, mtime 2026-12-18, pre-existing and not touched.

### Unverified reference — not an evidence anchor (finding H-1: OPEN)

An instruction reportedly received 2026-12-22 17:10 +07:00 is **NOT CONFIRMED** by the PM.
- Reported SHA-256, **unverified**: `c551563fbe2583b173a129fb989ee5813fbb93947aff62412e08b98febab5855`. The hash does not establish authorship or authenticity.
- It is not an authoritative PM instruction. No statement, change or approval in these documents relies on it.
- No copy is kept in the evidence archive as PM evidence.
- H-1 closes only when the original instruction is supplied again and explicitly verified.

## Conclusions → evidence

| # | Conclusion | Evidence (artifact : location) | Label |
|---|---|---|---|
| 1 | Base package v2.3.1 intact | `baseline/inventory_check.txt`; `baseline/archive.sha256` | [Verified] |
| 2 | Final package is rc4 and intact | `out/…v2.3.2.zip.sha256`; `AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc4.md` §1 | [Verified] |
| 3 | Planning generator reproduces rc4 byte-for-byte | Agent D addendum rc4 (scratch rebuild, build 0 / validate 0) | [Verified — structural] |
| 4 | Agent D overall verdict on rc4: **PASS WITH CONDITIONS** (F-01 PASS WITH CONDITIONS — D6-01 MINOR; F-02, F-03, F-04, T-LBL-03 PASS) | `AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc4.md`; history in `AGENT_D_FINAL_DELTA_RECHECK.md` (rc2 FAIL) and the rc3 addendum (rc3 FAIL; retained outside the repository, see `PUBLICATION_CONTROL.md` §2) | [Verified — independent reviewer report] |
| 5 | T-LBL-03 split into T-LBL-03a (MSR) / T-LBL-03b (STRETCH) | `pkg:M01_MSR_test_specifications.md`; `pkg:M01_test_catalogue.md`; `pkg:M01_acceptance_criteria.md` A-AC-03; `pkg:M01_track_A_traceability_matrix.csv` rows A-001/7/8/13; `T_LBL_03_SCOPE_SEPARATION.md` | [Verified] |
| 6 | STRETCH tests cannot become MSR gates (structural guard) | `pkg:generator/validate.py` rule R6.9; mutation tests (author: 1; Agent D: 3) all exit 1 | [Verified — structural] |
| 7 | Package v2.3.2 (20 Dec): MSR 19.25 pd and A03 2.0 = 1.0 + 1.0. Since the A-009 decision of 2026-12-22: A03 MSR 1.5, MSR 19.75; the A02 additions are estimated at +0.5 pd `[Assumption]`, which gives 20.25 pd if I01a, A01 and A02 are done in full | `pkg:M02_capacity_calculation.md`; `pkg:M01_dependency_matrix.csv` `msr_effort_pd` sum; Agent D F-02 | [Verified] for the package figures and the PM's 19.75; [Assumption] for the A02 +0.5 pd |
| 8 | PD-01 = B-Defer, PD-23 = B′, PD-30 = (b) APPROVED | `evidence/PM_instruction_2026-12-20_final_closure.txt` §6; recorded in `pkg:PM_DECISION_BRIEF.md`, `pkg:M01_open_decisions.md`, `pkg:00_EXECUTIVE_SUMMARY.md`, `pkg:M02_master_workplan.md` | [Verified] (date = instruction received; approval date not stated) |
| 9 | PD-02 GRANTED CONDITIONALLY, in effect for A01, A02, A03-MSR, B01, B05, B03-FC and B04-FC, and since 2026-12-24 for A04-R and A05 (`main.py`, `predict.py`); PD-31 = (a). Both were OPEN on 20 Dec. PD-04, PD-06, PD-07, PD-10, PD-11 and PD-14 were OPEN on 20 Dec and are now DECIDED (row 18). PD-03 is DECIDED (row 13) | `PM_DECISION_RECORD_APPROVAL_PACKAGE_2026-12-22.md`; `PM_DECISION_RECORD_START_INSTRUCTIONS_2026-12-22.md`; `PM_DECISION_RECORD_START_B01_B05_2026-12-22.md`; `PM_DECISION_RECORD_START_B03-FC_2026-12-23.md`; `PM_DECISION_RECORD_START_B04-FC_2026-12-23.md`; `PM_DECISION_RECORD_ACCEPT_B05_B01_B03-FC_START_I01b_2026-12-23.md`; `FINAL_OPEN_DECISION_REGISTER.md`; `pkg:M02_master_workplan.md` §5 ("not granted", 20 Dec) | PM decision (conditional) |
| 10 | PD-05, PD-32, legal basis for opening: LEGAL CONFIRMATION REQUIRED. For PD-05 the PM chose option (a) on 2026-12-23 | `PM_DECISION_RECORD_ACCEPT_B04-FC_I01b_PD-05a_2026-12-23.md`; `FINAL_OPEN_DECISION_REGISTER.md`; `pkg:M01_commitment_opening_store.md` | [Legal confirmation needed] |
| 11 | Fabric deployment-level Q-04: NOT VERIFIABLE | `pkg:PM_DECISION_BRIEF.md` PD-30 analysis; `modules/blockchain-ledger/network/deploy.sh:12`; no tracked `configtx` | [Unverified for this repo] |
| 12 | A-009 is OPEN. A03-MSR (PR #18, `5aa7356`) mitigates it at unit level within the approved scope; it is not removed. The PM accepted A03-MSR at unit level on 2026-12-22 22:51 and keeps A-009 OPEN. It was deferred to A05 on 20 Dec; A05-P (PR #51) mitigates it further with fake models. The PM has not accepted A05, and A-009 stays OPEN | `PM_DECISION_RECORD_START_B01_B05_2026-12-22.md`; `wp-reports/WP_A03-MSR.md`; `pkg:M01_track_A_traceability_matrix.csv` row A-009; `PM_DECISION_RECORD_DESIGN_NOTE_B01_2026-12-22.md` | [Verified] |
| 13 | G1 APPROVED WITH CONDITIONS; PD-03 DECIDED = Option C. Q-11 compliance remains unresolved: no verified PM record states whether PDC satisfies it. Historical status on 20 Dec: G1 NOT APPROVED, PD-03 open | PM instructions received 2026-12-21 19:13 and 2026-12-22 00:53 (G1, PD-03) and 2026-12-22 17:51 (Q-11 unresolved) (integrity anchors); `FINAL_OPEN_DECISION_REGISTER.md` PD-03 and G1; `G1_G2_FINAL_REASSESSMENT.md` §G1 | PM decision (planning readiness only) |
| 14 | G2 APPROVED (2026-12-22 21:00), with the operator attestation waived, not received. Started on 2026-12-22: I01a, A01, A03-MSR (21:16), B01, B05 (22:51), and on 2026-12-23: B03-FC (00:07), B04-FC (02:27), I01b (13:06), A02 (13:36, synthetic data only), I02 (20:42, synthetic data only), A06 and I03 (22:25, synthetic data only), and on 2026-12-24: A04-R, A05 and WP-06A (08:30). Historical: G2 was NOT APPROVED until then | `PM_DECISION_RECORD_G2_APPROVAL_2026-12-22.md`; `PM_DECISION_RECORD_START_B03-FC_2026-12-23.md`; `PM_DECISION_RECORD_START_B04-FC_2026-12-23.md`; `PM_DECISION_RECORD_ACCEPT_B05_B01_B03-FC_START_I01b_2026-12-23.md`; `PM_DECISION_RECORD_START_B01_B05_2026-12-22.md`; `PM_DECISION_RECORD_START_INSTRUCTIONS_2026-12-22.md`; `PM_DECISION_RECORD_START_A02_SYNTHETIC_PD-09_2026-12-23.md`; `PM_DECISION_RECORD_START_I02_SYNTHETIC_2026-12-23.md`; `PM_DECISION_RECORD_ACCEPT_I02_A02_CORRECTION_START_A06_I03_2026-12-23.md`; `G1_G2_FINAL_REASSESSMENT.md` §G2. Historical 20 Dec package state: eleven-item set in `pkg:00_EXECUTIVE_SUMMARY.md` and `pkg:M02_master_workplan.md` G2 row (Agent D D5-02 closed) | PM decision |
| 15 | Historical B′ figures (old model of 20 Dec; the 22 Dec start milestone is MISSED): RC 7 / 18 / 28 Jan; buffer 0.93 d; offset 2 → 19 Jan (misses B′) | `pkg:M02_capacity_calculation.md` §3–§3a | [Assumption-based model] |
| 16 | As of 20 Dec: all implementation tests NOT RUN and no implementation existed. Since 2026-12-22, `main` `844e22d` (PR #13) holds code and tests labelled I01a, A01 and A02. That code was not accepted. I01a was accepted later at unit/contract scope (PR #16, `8a2d07e`); A03-MSR was accepted at unit level (PR #18); B05, B01, B03-FC, B04-FC and I01b were accepted at unit level (PR #21, #20, #25, #27 with #29, #28); A01 and A02 were accepted with fake models and synthetic data (PR #33) (A02: with A-AC-02 INCOMPLETE, see the sixteenth update); I02 was accepted on synthetic data (PR #39, `48909f2`) | `PM_DECISION_RECORD_I01A_ACCEPTANCE_2026-12-22.md`; `PM_DECISION_RECORD_START_B01_B05_2026-12-22.md`; `PM_DECISION_RECORD_ACCEPT_B05_B01_B03-FC_START_I01b_2026-12-23.md`; `PM_DECISION_RECORD_ACCEPT_B04-FC_I01b_PD-05a_2026-12-23.md`; `PM_DECISION_RECORD_ACCEPT_A02_A01_PD-09B_CONFIG_2026-12-23.md`; `PM_DECISION_RECORD_ACCEPT_I02_A02_CORRECTION_START_A06_I03_2026-12-23.md`; `wp-reports/`; `pkg:M01_test_catalogue.md` statuses | [Verified] |
| 17 | Plan K, most likely scenario (RC = T0 + 14 working days) APPROVED; the 1 Jan 2027 deadline is dropped. T0 = 2026-12-22 (start instructions of 21:16). The earlier proposal is `B_PRIME_SCHEDULE_PROPOSAL_2026-12-22.md` | `PM_DECISION_RECORD_APPROVAL_PACKAGE_2026-12-22.md`; `PHASE1_APPROVAL_PACKAGE_2026-12-22.md` §7 | PM decision; the durations are an [Assumption-based model] |
| 18 | Ledger design note B01 revision 3 APPROVED as design baseline; PD-04, PD-06, PD-07, PD-10, PD-11, PD-14 = (a); A-009 = option (ii) | `PM_DECISION_RECORD_DESIGN_NOTE_B01_2026-12-22.md`; `LEDGER_DESIGN_NOTE_B01_DRAFT_2026-12-22.md`; `FINAL_OPEN_DECISION_REGISTER.md` | PM decision (planning and design only; no G2, no PD-02) |
| 19 | The operator attestation on old run directories was never received; the PM waived it (2026-12-22 21:00). The state of the operator machines is unknown | No such record in the archive or the repository | [Verified] |
| 20 | The code that PR #13 put on `main` (`844e22d`) does not meet the approved criteria of I01a, A01 or A02. No secret or real data was committed | `reviews-2026-12-22/AGENT_N_PR13_AUDIT.md` | [Verified — independent reviewer report; scratch tests on synthetic data, not acceptance evidence] |
| 21 | State on 2026-12-24, `main` `035ff6a`: PR #41 to #52 merged; CI run #125 success (earlier: `0ef20ed`, run #122); no finding closed; ledger design notes not approved; no ledger code authorised; Phase 1 not release-ready | `PM_DECISION_RECORD_ANSWERS_DECISION_PACKAGE_2026-12-24.md`; `PM_DECISION_RECORD_POST_MERGE_LEDGER_INPUTS_2026-12-24.md`; `wp-reports/WP_2026-12-24_A04-R_A05_WP-06A.md`; `evidence/main-0ef20ed/`; `evidence/main-035ff6a/`; `docs/release/RELEASE_NOTES.md` | [Verified] for the repository state; PM decisions as quoted in the records |

## Closure documents (SHA-256 prefix at writing time)

These prefixes are the pre-correction values of 2026-12-20. Documents in this directory were corrected afterwards. The corrections are recorded in `PUBLICATION_CONTROL.md` §1, and the current SHA-256 values of the corrected documents in §4.

- `AGENT_D_FINAL_DELTA_RECHECK.md` b46e439d…
- `AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc3.md` 8f4aaaa6… — **retained outside the repository; not published** (`PUBLICATION_CONTROL.md` §2)
- `AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc4.md` 03cfddcd…
- `T_LBL_03_SCOPE_SEPARATION.md` c91c0740…
- `FINAL_OPEN_DECISION_REGISTER.md` 16eea5a9…
- `PM_DECISION_BRIEFS.md` d391563b…
- `G1_G2_FINAL_REASSESSMENT.md` c49088e5…
- `CHANGELOG.md` f0121bb4… (final value changes when this index is listed in it)
