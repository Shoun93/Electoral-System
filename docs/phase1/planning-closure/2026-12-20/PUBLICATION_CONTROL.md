# Publication control — Phase 1 planning closure (2026-12-20)

Control record for the documents in this directory. Created by documentation task **PR12-DOC-REMEDIATION-01** (PM-authorised, documentation only, 2026-12-21).

This record does not remediate any vulnerability, authorise implementation or publication, or change any decision. G1 is APPROVED WITH CONDITIONS by PM decision (planning readiness only; historical status on 20 Dec: NOT APPROVED). G2 is APPROVED since 2026-12-22 21:00 +07:00 (operator attestation waived, not received). PD-02 takes effect per WP with its start instruction. I01a, A01 and A03-MSR were started on 2026-12-22 21:16 +07:00, B01 and B05 at 22:51, and on 2026-12-23 B03-FC at 00:07, B04-FC at 02:27, I01b at 13:06, A02 at 13:36, I02 at 20:42, and A06 followed by I03 at 22:25 (these four on synthetic data only), and on 2026-12-24 at 08:30 A04-R, A05 and WP-06A; no other WP may start, including I04 and the ledger WPs B02, B03 and B04. PR #13 nevertheless merged implementation code to `main` on 2026-12-22 (`844e22d`) without a recorded authorisation. The PM kept that code as NOT ACCEPTED (option K, 2026-12-22 20:38 +07:00). The corrected I01a, A01 and A02 were accepted later, each within its stated limits (A02: see the correction in the fifteenth update).

## 1. Corrections made after the initial publication commit

The initial publication commit is `1d7b08bfd494251099dbd7aae6220560df49485d` (parent `main` `9be84046a8b9d8281f5e0f018794a0eeaab150e7`).

Independent Review Agent E found that seven statements described the PD-30(b) remediation as if it were already in effect. They have been corrected in:
- `FINAL_PM_HANDOFF.md` §7 (two statements);
- `FINAL_OPEN_DECISION_REGISTER.md`: PD-30 Security/integrity, PD-30 Boundary, and FAB-Q04 Question / Known path 1;
- `G1_G2_FINAL_REASSESSMENT.md`: G1 row 5 and G2 row 9.

The corrected statements say:
- **B-026 was reachable at source level** on `main` until PR #25 (read at `9be8404` and `d5a2bee`): the three functions were enabled and no guard existed. Since PR #25 they return `DISABLED_PENDING_B03_Q04` (read at `718e4bd`). B-026 stays OPEN until B03.
- **PD-30(b) / B03-FC is a chaincode-level control on `main` since PR #25,** accepted at unit level only. It is not a deployment-level control.
- Source-level reachability does not by itself establish practical exploitability on a deployed Fabric network.

Related wording corrections:
- `FINAL_OPEN_DECISION_REGISTER.md` (PD-04): the fallback key files are described as something the current code *would create* when `BALLOT_SALT_KEY` is not set. The register no longer states that such files exist.
- Planning-decision qualifiers were added beside the PD-30 approval in the register summary, the PD-30 status line and `PM_DECISION_BRIEFS.md`.
- rc3 references in `EVIDENCE_INDEX.md` and `CHANGELOG.md` now state that the file is retained outside the repository (§2).
- Follow-up corrections after independent review Agent F (PASS WITH CONDITIONS):
  - `FINAL_PM_HANDOFF.md`: bold-marker fix.
  - `G1_G2_FINAL_REASSESSMENT.md` G2 row 15: the deferred-workflow controls are now qualified as planned and not implemented.
  - `EVIDENCE_INDEX.md`: added a pointer to the post-correction hashes in §4.
  - FAB-Q04: now quotes the exact `deploy.sh:12` policy string and full path.
- Post-push remediation after independent review Agent G (G-01, G-02; PM-authorised 2026-12-21):
  - G-01: `G1_G2_FINAL_REASSESSMENT.md` (planning-completeness row and G1 row 6) and `T_LBL_03_SCOPE_SEPARATION.md` §8 now cite the final Agent D verdict, **PASS WITH CONDITIONS** (`AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc4.md`). The rc2 report's FAIL is kept as historical.
  - G-02: statements that no repository file, branch, PR, workflow or git operation was changed are now scoped to the planning and evidence work completed **as of 2026-12-20, before PR #12 was published**. They do not cover the later publication and corrections recorded here. Edited: `FINAL_PM_HANDOFF.md` (§1, closing boundary), `FINAL_OPEN_DECISION_REGISTER.md` (closing list), `CHANGELOG.md` (scope line), `T_LBL_03_SCOPE_SEPARATION.md` (header).
- PM decision alignment (2026-12-22; PM-authorised, documentation only; PM instructions received 2026-12-21 19:13 +07:00, 2026-12-22 00:53 +07:00 and 2026-12-22 17:51 +07:00):
  - `FINAL_OPEN_DECISION_REGISTER.md` and `G1_G2_FINAL_REASSESSMENT.md`: record G1 APPROVED WITH CONDITIONS, PD-03 Option C and its conditions, Conditional G2 option B, the I01 exception and L-001 as an open residual risk. Independent review is stated to be recommended assurance only, superseded 20 Dec analysis is labelled historical, and G2 row references are corrected.
  - `FINAL_OPEN_DECISION_REGISTER.md` (PD-03): separates the Option C decision from proof of Q-11 compliance, which remains unresolved.
  - `FINAL_PM_HANDOFF.md`, `EVIDENCE_INDEX.md`, `PM_DECISION_BRIEFS.md` and this record: current G1, G2 and PD-03 statuses aligned with those decisions. The 20 Dec statuses are kept as historical.
  - `EVIDENCE_INDEX.md`: integrity anchors added for the PM instructions received 2026-12-21 19:13, 2026-12-22 00:53 and 2026-12-22 17:51. The copies are kept outside the repository, in the same external archive as the 20 Dec instruction.
  - No finding was remediated, no WP was authorised and no schedule was changed. B-002, B-026 and L-001 remain OPEN.
- Follow-up after independent review Agent I (PASS WITH CONDITIONS; PM instruction received 2026-12-22 17:51 +07:00):
  - **H-1 — OPEN.** An instruction reportedly received 2026-12-22 17:10 +07:00 is not confirmed by the PM. It is not an authoritative PM instruction. Text that had relied on it was removed or rewritten from the verified copies listed in `EVIDENCE_INDEX.md`. Its reported hash appears there only as an unverified reference. Closure requires the original instruction and explicit verification.
  - Corrected: M-1 (source of the Q-11 statements), M-2 (evidence location), M-3 (22 Dec start recorded as MISSED under the old B′ model; old dates kept as history), L-1, L-2, L-5, L-6, L-7 and L-8 (wording, quotations and path conventions).
  - L-3: the G2-2 status is quoted from `M02_master_workplan.md` §6.
  - Open for the PM [CẦN PM XÁC NHẬN]: Q-11 compliance, L-4 (scope of Q-12), L-9 (release effect of L-001) and a new schedule (at that time; plan K was approved on 2026-12-22 at 20:38 +07:00).
- Later edits on 2026-12-22 (documentation only):
  - PM instruction received 18:33 +07:00: `EVIDENCE_INDEX.md` records the status and limits of the external archive.
  - PM instructions received 18:44 and 18:52 +07:00: evidence anchors added. The design note had to be approved before the G2 request (`G1_G2_FINAL_REASSESSMENT.md`, `FINAL_PM_HANDOFF.md`).
  - PM decisions received 2026-12-22 19:31, 20:08 and 20:10 +07:00, with permission for these edits received at 20:11 +07:00: all six documents aligned. Design note B01 approved; PD-04, PD-06, PD-07, PD-10, PD-11 and PD-14 decided; A-009 fix planned in A03; G2 open set reduced to four items. The 20 Dec statuses are kept as historical.
  - No finding was closed and no WP was authorised. G2 stayed NOT APPROVED at that time and H-1 remains OPEN. Independent review Agent L (2026-12-22): PASS WITH CONDITIONS. Corrections made in response to it are listed below.
  - Corrections after Agent L: statements that PR #13 (`844e22d`) had made untrue; a notice about PR #13 in five documents; effort figures; a register entry for the design note; exact decision times; path conventions. The disposition of PR #13 was open for the PM at that time. The delta check by Agent L gave PASS for the six documents. After it, only two LOW findings were corrected (three historical dates and one status in the 20 Dec record; one evidence label) and evidence rows were added or re-hashed.
  - Those edits were published in PR #14 and merged to `main` on 2026-12-22 at 20:40 +07:00 (`56d43e7`). GitHub shows no review on it, and the account that opened it also merged it. The merge approves no gate.
  - PM decisions received 2026-12-22 20:38 +07:00: all six documents aligned on branch `docs/phase1-approval-decisions-2026-12-22`, after independent review Agent O (PASS WITH CONDITIONS; its 14 findings were corrected). G2-1 approved; PD-02 granted conditionally; PD-31 decided; plan K approved; PR #13 option K. No finding was closed. G2 stayed NOT APPROVED at that time and H-1 remains OPEN. Personal names are kept out of the repository.
  - PM decisions received 2026-12-22 20:53 +07:00: all six documents aligned on the same branch. Lead named; agent coding, I01a scope, E-2 and the two A01 values decided. G2 stayed NOT APPROVED at that time, because the operator attestation was missing. No finding was closed. Independent delta review Agent O: PASS WITH CONDITIONS; its 8 findings were corrected.
  - PM decision received 2026-12-22 21:00 +07:00: G2 approved, operator attestation waived. All six documents aligned on the same branch. Independent review Agent O: PASS WITH CONDITIONS; its 6 findings were corrected. No WP was started and no finding was closed. H-1 remains OPEN.
  - PM instruction received 2026-12-22 21:16 +07:00: start of I01a, A01 and A03-MSR recorded in all six documents. No finding was closed. Independent delta review Agent O: PASS WITH CONDITIONS; its 5 findings were corrected.
  - The three WPs were published in separate pull requests: #16 (I01a), #17 (A01) and #18 (A03-MSR). The account that opened #16 also merged it on 2026-12-22, without a review on GitHub. A merge is not an acceptance.
  - PM decision received 2026-12-22 about 22:31 +07:00: I01a accepted for unit/contract scope; recorded in all six documents, with the merges of PR #10 and PR #15 to #18. No finding was closed. Independent delta review Agent O: PASS WITH CONDITIONS; its 6 findings were corrected.
  - PM decision received 2026-12-22 22:51 +07:00: start of B01 and B05, scope of A01, acceptance of A03-MSR at unit level, PR #10; recorded in all six documents. No finding was closed. Work in PR #20, #21 and #22 was not merged at that time. Independent delta review Agent O: PASS WITH CONDITIONS; its 8 findings were corrected. Those corrections were not reviewed again.
  - PM decision received 2026-12-22 23:22 +07:00 (`--csv`, A01 scope) and the merge of PR #19 to #22: recorded in all six documents. No finding was closed. Independent delta review Agent O: FAIL, because A-AC-07 was reported PASS. Its 4 findings were corrected; delta check: PASS.
  - PM instruction received 2026-12-23 00:07 +07:00 (start of B03-FC) and the merge of PR #23 and #24: recorded in all six documents. No finding was closed. Independent delta review Agent O: PASS; its 6 low findings were corrected.
  - PM decision received 2026-12-23 00:34 +07:00 (texts of B03-FC, acceptance after the merge, B04-FC preparation, branch protection): recorded in all six documents. No finding was closed. Independent delta review Agent O: PASS WITH CONDITIONS; its 5 findings were corrected. Those corrections were not reviewed again.
  - PM decisions received 2026-12-23 02:27 and 13:06 +07:00 (start of B04-FC and I01b, acceptance of B05, B01 and B03-FC at unit level, no branch protection) and the merge of PR #25 to #27: recorded in all six documents. No finding was closed. Independent delta review Agent O: PASS WITH CONDITIONS; its 8 findings were corrected. Delta review 10 found all eight corrections in place.
  - PM decisions received 2026-12-23 13:22, 13:26 and 13:27 +07:00 (PR #29, acceptance of B04-FC and I01b at unit level, one GitHub account, PD-05 option (a) without legal confirmation) and the merge of PR #28 to #31: recorded in all six documents. No finding was closed. Independent delta review Agent O (review 11): PASS WITH CONDITIONS; its 5 findings were corrected. Delta review 12 found no further findings.
  - PM decisions received 2026-12-23 13:36 and 19:39 +07:00 (start and acceptance of A02, acceptance of A01, both with fake models and synthetic data; PD-09 option B; `data.origin`; no training) and the merge of PR #32 and #33: recorded in all six documents. No finding was closed. Independent delta review Agent O (review 13): PASS WITH CONDITIONS; its 9 findings were corrected. The final check found two small text errors, corrected.
  - PM decisions received 2026-12-23 20:42 and 22:14 +07:00 (start of I02 on synthetic data; console of `predict.py`), the correction of the A02 status for T-XA-13, and the merge of PR #34 to #38: recorded in all six documents and in the module README. No finding was closed. Independent delta review Agent O (review 14): FAIL, because A-AC-02 was shown as passed; its 9 findings were corrected. Final check of `1c7e738`: PASS; two of its three small findings are corrected.
  - PM decision received 2026-12-23 22:25 +07:00 (acceptance of I02; A02 stands with A-AC-02 INCOMPLETE; start of A06 and I03) and the merge of PR #39 and #40: recorded in all six documents. No finding was closed. Independent delta review Agent O (review 15): PASS WITH CONDITIONS; its 5 findings on these documents were corrected.
  - PM instructions and decisions received 2026-12-24 07:51, 08:30 and 10:34 +07:00, and the merge of PR #41 to #52: recorded in all six documents, with OD-1 to OD-16 by title. No finding was closed. An independent reviewer (Agent O) gave FAIL on the first version, because A-AC-04 and A-AC-05 were shown as passed; the findings were corrected.

**Not changed:**
- The Agent D review reports in this directory, `CLOSURE_INVENTORY.sha256` and `Electoral-System-M00-M02-v2.3.2.zip.sha256`. (`T_LBL_03_SCOPE_SEPARATION.md` was unchanged until the G-01/G-02 remediation above.)
- The Agent D reports are review evidence and are kept as written. Their statements about PD-30(b) describe the planning documents they reviewed; none of the three Agent D reviews checked whether the B03-FC guards exist in code.
- The source planning package v2.3.2, which is held outside the repository, still contains the original wording.

## 2. Agent D rc3 addendum — retained outside the repository

| Item | Value |
|---|---|
| File | `AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc3.md` |
| SHA-256 | `8f4aaaa6cbb32cab8793a725ac4034efe098a4b26936dec7a0edc343fa1e99d5` |
| Location | retained **outside the repository**, inside the source closure package `Electoral-System-final-closure-2026-12-20.zip` (SHA-256 `f0bdffbe7edf4b1dd694a6a0f38c1d3bf760ba0ef021fcd032d4e5dce0d34aaf`) |
| Status | **not a published repository artifact**, and not included in PR #12 |

The checksum identifies the retained evidence.

References to this file elsewhere in this directory identify the evidence by name and checksum. They do not imply that the file is in the repository. This applies to `CLOSURE_INVENTORY.sha256`, `EVIDENCE_INDEX.md`, `CHANGELOG.md`, `FINAL_PM_HANDOFF.md` and `AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc4.md`.

## 3. Fabric documentation limitation — **DEFERRED**

- The repository README declares Hyperledger Fabric **3.1.5**.
- The repository does not pin the Fabric version actually installed.
- Agent E could not retrieve the official `release-3.1` (or `release-3.0`) documentation during its review.
- Agent E checked the lifecycle findings (default MAJORITY `LifecycleEndorsement`; per-organisation chaincode packages) against the `latest` and `release-2.5` documentation.
- Whether these findings apply to the exact Fabric 3.1.5 deployment **remains to be verified**.
- The FAB-Q04 entry stays **NOT VERIFIABLE**, and its Fabric statements stay `[Unverified for this repo]`.

**Status: DEFERRED.** Owner: PM and network owner.

## 4. Inventories and checksums

- `CLOSURE_INVENTORY.sha256` is the inventory of the **source closure package** as of 2026-12-20. It is not an inventory of this directory.
  - It lists two files that are not published: the rc3 addendum and the binary `Electoral-System-M00-M02-v2.3.2.zip`.
  - It records the **pre-correction** hashes of the seven files corrected in §1 (six in PR12-DOC-REMEDIATION-01, plus `T_LBL_03_SCOPE_SEPARATION.md` in the G-01/G-02 remediation), so `sha256sum -c` reports those seven as FAILED by design.
- `Electoral-System-M00-M02-v2.3.2.zip.sha256` identifies the inner planning package (rc4), which is held outside the repository.
- Post-correction SHA-256 of the corrected files (this control file is excluded):

```
1b6fe1fa71cef4cd6507cee828b0011f4c87e3ebb1965f34217bcc0f84167303  CHANGELOG.md
e2a2289072cde7b9ac0392a070daaf46b7e3ce8a018f4f8d88b76dabafb4ff26  EVIDENCE_INDEX.md
b50de93623912b0d5a29c6df37ea2c5eaa244c8c240e014170235f5023377269  FINAL_OPEN_DECISION_REGISTER.md
cc51163d808e8c98a0f1e92508c4219750370679def483fffddedc4c8934b08c  FINAL_PM_HANDOFF.md
55cf9ac99eac18a2041ea330bc5568c8a98bfb177a21aaf6c98a820fb25b28b5  G1_G2_FINAL_REASSESSMENT.md
1905dcd0d0094a5ae90d461ea2ad636bdf89cee55260b954e06933570c9791c9  PM_DECISION_BRIEFS.md
69be8019c723d4a65277b8342586aaf4a6339b70b412e07fc4da7f4ad8ce21ec  T_LBL_03_SCOPE_SEPARATION.md
```

The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template.
