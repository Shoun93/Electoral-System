# Publication control — Phase 1 planning closure (2026-12-20)

Control record for the documents in this directory. Created by documentation task **PR12-DOC-REMEDIATION-01** (PM-authorised, documentation only, 2026-12-21).

This record does not remediate any vulnerability, authorise implementation or publication, or change any decision. G1/G2 remain NOT APPROVED, and Phase 1 remains ON HOLD.

## 1. Corrections made after the initial publication commit

The initial publication commit is `1d7b08bfd494251099dbd7aae6220560df49485d` (parent `main` `9be84046a8b9d8281f5e0f018794a0eeaab150e7`).

Independent Review Agent E found that seven statements described the PD-30(b) remediation as if it were already in effect. They have been corrected in:
- `FINAL_PM_HANDOFF.md` §7 (two statements);
- `FINAL_OPEN_DECISION_REGISTER.md`: PD-30 Security/integrity, PD-30 Boundary, and FAB-Q04 Question / Known path 1;
- `G1_G2_FINAL_REASSESSMENT.md`: G1 row 5 and G2 row 9.

The corrected statements say:
- **B-026 is reachable at source level** on `main` `9be8404`. `CommitBatch`, `AttestEmptySet` and `ProposeSupersedeExpectedSet` are enabled, and no `DISABLED_PENDING` or equivalent guard exists.
- **PD-30(b) / B03-FC is a proposed remediation, not an existing security control.** B03-FC is planned but not authorised (PD-02), implemented or merged.
- Source-level reachability does not by itself establish practical exploitability on a deployed Fabric network.

Related wording corrections:
- `FINAL_OPEN_DECISION_REGISTER.md` (PD-04): the fallback key files are described as something the current code *would create* when `BALLOT_SALT_KEY` is not set. The register no longer states that such files exist.
- Planning-decision qualifiers were added beside the PD-30 approval in the register summary, the PD-30 status line and `PM_DECISION_BRIEFS.md`.
- rc3 references in `EVIDENCE_INDEX.md` and `CHANGELOG.md` now state that the file is retained outside the repository (§2).
- Follow-up corrections after independent review Agent F (PASS WITH CONDITIONS):
  - `FINAL_PM_HANDOFF.md`: bold-marker fix.
  - `G1_G2_FINAL_REASSESSMENT.md` G1 row 15: the deferred-workflow controls are now qualified as planned and not implemented.
  - `EVIDENCE_INDEX.md`: added a pointer to the post-correction hashes in §4.
  - FAB-Q04: now quotes the exact `deploy.sh:12` policy string and full path.

**Not changed:**
- The Agent D review reports in this directory, `CLOSURE_INVENTORY.sha256`, `Electoral-System-M00-M02-v2.3.2.zip.sha256` and `T_LBL_03_SCOPE_SEPARATION.md`.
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
  - It records the **pre-correction** hashes of the six files corrected in §1, so `sha256sum -c` reports those six as FAILED by design.
- `Electoral-System-M00-M02-v2.3.2.zip.sha256` identifies the inner planning package (rc4), which is held outside the repository.
- Post-correction SHA-256 of the corrected files (this control file is excluded):

```
3faa288ad5847b0ec5c1b457e815ff5421ce35a9dda4d4b2972333a18cb69451  CHANGELOG.md
08703e9ca87a618ebab53fa5374fe1caf321598270df1672c000f9abbb039301  EVIDENCE_INDEX.md
9aa89050a9b735de797d47fd6d58aa3ba08ecb6074d55c09acd4b78eb90c367f  FINAL_OPEN_DECISION_REGISTER.md
eb05212294c5539d9f7531e82f77787ecdbcfead367eb172c82d796291e8cb8e  FINAL_PM_HANDOFF.md
3f6654e35b23121f5b3cbd408ffecfc316abd7b016ad2f26b1515a7f050ac0b4  G1_G2_FINAL_REASSESSMENT.md
c7338bd054e6e4398f77be9bc28d95bf889b0848f99307b762b952a28b9c25d6  PM_DECISION_BRIEFS.md
```

The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template.
