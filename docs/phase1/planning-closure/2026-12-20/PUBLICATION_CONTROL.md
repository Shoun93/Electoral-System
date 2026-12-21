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
- Post-push remediation after independent review Agent G (G-01, G-02; PM-authorised 2026-12-21):
  - G-01: `G1_G2_FINAL_REASSESSMENT.md` (planning-completeness row and G1 row 6) and `T_LBL_03_SCOPE_SEPARATION.md` §8 now cite the final Agent D verdict, **PASS WITH CONDITIONS** (`AGENT_D_FINAL_DELTA_RECHECK_ADDENDUM_rc4.md`). The rc2 report's FAIL is kept as historical.
  - G-02: statements that no repository file, branch, PR, workflow or git operation was changed are now scoped to the planning and evidence work completed **as of 2026-12-20, before PR #12 was published**. They do not cover the later publication and corrections recorded here. Edited: `FINAL_PM_HANDOFF.md` (§1, closing boundary), `FINAL_OPEN_DECISION_REGISTER.md` (closing list), `CHANGELOG.md` (scope line), `T_LBL_03_SCOPE_SEPARATION.md` (header).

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
08703e9ca87a618ebab53fa5374fe1caf321598270df1672c000f9abbb039301  EVIDENCE_INDEX.md
072e3ef9bfedb5d0adb081e77dc1f55f7473244fc111dc29bff270319a85961a  FINAL_OPEN_DECISION_REGISTER.md
56e1601fc496b5669e029ff3764c1ee97382be0305fb72ad8c746f29bb4c40b6  FINAL_PM_HANDOFF.md
e9f8c55161a705e9b357ec307c444d137c65e5a6b70cabbdaa72ebe429cc78bc  G1_G2_FINAL_REASSESSMENT.md
c7338bd054e6e4398f77be9bc28d95bf889b0848f99307b762b952a28b9c25d6  PM_DECISION_BRIEFS.md
69be8019c723d4a65277b8342586aaf4a6339b70b412e07fc4da7f4ad8ce21ec  T_LBL_03_SCOPE_SEPARATION.md
```

The generated ballot template is a project-owned research drawing and is NOT an official electoral ballot template.
