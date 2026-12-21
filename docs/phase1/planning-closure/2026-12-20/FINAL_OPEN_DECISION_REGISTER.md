# Final open-decision register (Workstream C)

Package: Electoral-System M00–M02 v2.3.2. Recorded: **Sun 2026-12-20 17:35 +07:00** (Asia/Ho_Chi_Minh).
Historical deadline for start-of-work decisions under B′: **end of Mon 21 Dec 2026**. At the time of recording this deadline **has not passed**. Nothing here is backdated.

Sources:
- PM approvals: PM instruction received 20 Dec 2026 (§6 "Already approved decisions"; no approval date stated) (`evidence/PM_instruction_2026-12-20_final_closure.txt`, SHA-256 in `EVIDENCE_INDEX.md`).
- Everything else: package v2.3.2 (`PM_DECISION_BRIEF.md`, `M01_open_decisions.md`, `M02_capacity_calculation.md` §3a, `M02_master_workplan.md` §5–§6).

Rule applied: a recommendation is not an approval. A status is **APPROVED** only when the PM instruction says so in writing. No approval was inferred.

## Summary

| ID | Status | Blocks G1 | Blocks G2 | Needed by (expected scenario) |
|---|---|---|---|---|
| PD-01 | **APPROVED** (B-Defer, PM instruction received 20 Dec 2026) | — | — | — |
| PD-23 | **APPROVED** (B′ planning baseline, PM instruction received 20 Dec 2026) | — | partly (staffing assumptions, see G2 item 6) | — |
| PD-30 | **APPROVED** (option b, fail-closed default, PM instruction received 20 Dec 2026) — planning decision; remediation B03-FC not implemented | — | — (boundary applies) | — |
| PD-02 | OPEN | — | **Yes** | end of 21 Dec |
| PD-03 | OPEN | **Yes** | **Yes** | end of 21 Dec |
| PD-04 | OPEN | — | **Yes** (A01) | end of 21 Dec |
| PD-06 | OPEN | — | **Yes** (A02, B01) | end of 21 Dec |
| PD-07 | OPEN | — | **Yes** (A03) | end of 21 Dec |
| PD-10 | OPEN | — | **Yes** (B01) | end of 21 Dec |
| PD-11 | OPEN | — | **Yes** (B01, B02) | end of 21 Dec |
| PD-14 | OPEN | — | **Yes** (B01, B05) | end of 21 Dec |
| PD-31 | OPEN | — | **Yes** (B04-FC) | 8 Jan (B04-FC start) |
| PD-05 | LEGAL CONFIRMATION REQUIRED | — | **Yes** (A02) | 30 Dec (A02 start) |
| PD-32 | LEGAL CONFIRMATION REQUIRED | — | No (A01 may start with retention marked unresolved) | 14 Jan (I03 start) |
| LB-OPEN (legal basis for opening commitments) | LEGAL CONFIRMATION REQUIRED | — | not listed in package [CẦN PM XÁC NHẬN] | before any real opening |
| FAB-Q04 (Fabric deployment-level Q-04) | NOT VERIFIABLE | — | — | release readiness |
| G1 | OPEN — reassessed NOT APPROVED | — | — | end of 21 Dec |
| G2 | OPEN — reassessed NOT APPROVED | — | — | end of 21 Dec |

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
- **Cost/schedule/maintenance:** MSR 19.25 pd. RC 7 Jan (optimistic, conditional), 18 Jan (expected), 28 Jan (conservative). B′ buffer 0.93 working days. Holds only if start-of-work decisions arrive by the end of 21 Dec; offset 2 → day 19.07 misses B′.
- **Evidence:** PM instruction (approval); `M02_capacity_calculation.md` §3–§3a.
- **Owner:** PM. **Status: APPROVED — B′ planning baseline.** These are planning estimates, not delivery commitments.
- **Blocks:** G1 item closed. For G2 item (6) see `G1_G2_FINAL_REASSESSMENT.md`: the Member 1 reallocation is still marked `[Assumption: PM confirms in PD-23]`. The PM instruction does not state the allocation explicitly.

### PD-30 — Q-04 while B03 is deferred
- **Question:** how to stop an unapproved final set while full dual control (B03) is deferred?
- **Options:** (a) snapshot-bound approval B03-A (+2.00 pd; misses B′); (b) CommitBatch, AttestEmptySet and Supersede disabled (B03-FC); (c) full B03.
- **Security/integrity:** (b) is a **proposed** remediation (B03-FC) that would make these workflows fail closed at chaincode level once implemented; it is not an existing security control. **Current state at source level on `main` `9be8404`: `CommitBatch`, `AttestEmptySet` and `ProposeSupersedeExpectedSet` are enabled and no `DISABLED_PENDING` or equivalent guard exists.** B03-FC is planned but not authorised (PD-02), implemented or merged. `LockExpectedSet` is not final approval. Finding B-026 (P1, close unbound to snapshot) is open and **reachable at source level**; it would become unreachable only after B03-FC is implemented and merged. Source-level reachability does not by itself establish practical exploitability on a deployed Fabric network.
- **Privacy:** none.
- **Cost/schedule/maintenance:** (b) is inside the 19.25 pd.
- **Evidence:** PM instruction (approval); `PM_DECISION_BRIEF.md` PD-30; A-AC-23.
- **Owner:** PM. **Status: APPROVED — option (b), fail-closed default** (planning decision only; not yet implemented).
- **Boundary kept:** no claim that Q-04 is guaranteed at deployment level. See FAB-Q04. PD-30(b) is not implemented, so no workflow is currently disabled by it; this package changes no source code and enables nothing.
- **Blocks:** neither gate.

### PD-02 — Protected-file authorisation per WP
- **Question:** which WPs may touch which protected files?
- **Options:** (a) written authorisation per WP, MSR WPs only; (b) authorise nothing now (MSR cannot start); (c) a different mapping. No blanket authorisation is proposed.
- **Security/integrity:** per-WP scope limits change surface. Protected files include chaincode, `predict.py` and `configs/config.yaml`.
- **Privacy:** A01/A02 touch `secrets_store.py` (salt handling).
- **Cost/schedule/maintenance:** without it no MSR WP can start. Each day late moves the RC one day.
- **Evidence:** `M02_master_workplan.md` §5 (mapping; every row "not granted").
- **Owner:** PM. **Status: OPEN.** The procedure is defined. **No WP has written authorisation.**
- **WPs lacking approval:** A01, A02, A03 (MSR: `predict.py` only), B01, B03-FC, B04-FC, B05; contingent A02-X; stretch A05 and A03 remainder (`configs/config.yaml`); deferred A04-R.
- **Blocks:** G2.

### PD-03 — Salt custody architecture and Q-11 interpretation
- **Question:** where is the per-ballot salt held, and does a PDC count as "off-ledger" under Q-11?
- **Options:** A — external secret manager; B — Org3 encrypted vault + escrow; C — keep salt in PDC (only if the PM rules that PDC satisfies Q-11).
- **Security/integrity:** under A/B, Org3 cannot verify a commitment without the operator's salt. Under C, B-014 remains a documented privacy risk.
- **Privacy:** if PDC counts as ledger, Q-11 is currently violated (L-001).
- **Cost/schedule/maintenance:** A or B needs B07 (≥ 2.0 pd) and misses B′ per the generated sensitivity table. C costs nothing now.
- **Evidence:** `M01_salt_custody_options.md`; L-001 (`main.go:283`, STATIC).
- **Owner:** PM. **Status: OPEN.**
- **Blocks:** G1 (decides an MSR boundary) and G2. Whether Q-11 is a legal interpretation is outside this register; the package treats it as a PM interpretation.

### PD-04 — Salt key source and secret locations
- **Question:** key source for fail-closed A01, and where per-run key records, salt ciphertext and derived data live.
- **Options:** (a) operator-supplied environment variable now, KMS in Phase 2; (b) KMS/HSM now.
- **Security/integrity:** (a) relies on operator handling. When `BALLOT_SALT_KEY` is not set, the current code (`modules/ballot-validation-ai/src/secrets_store.py`, `encrypt_salts`) generates a fallback key and writes it beside the salt ciphertext with the suffix `.key_PROPOSED_FALLBACK_NOT_KMS`. Whether any such files exist on operator machines is not known; none is tracked in the repository. How such files are handled needs a decision.
- **Privacy:** `results_dir` is currently inside the work tree (`config.yaml:88`). It must move out or in-tree paths must be forbidden (A-AC-01).
- **Cost/schedule/maintenance:** (a) fits the schedule. (b) needs infrastructure that does not exist.
- **Evidence:** `PM_DECISION_BRIEF.md` PD-04.
- **Owner:** PM. **Status: OPEN.** **Blocks:** G2 (A01).

### PD-06 — image_sha256 in the commitment; hash-chain classification
- **Options:** (a) keep the hash in PDC only; the hash chain carries no plaintext; (b) drop the image hash from the commitment.
- **Also:** is any filename↔pseudo_id map allowed? Proposed default: none.
- **Security/integrity:** (b) weakens B01 duplicate detection.
- **Privacy:** (a) keeps an image-confirmation channel for image holders (see PD-10).
- **Cost/schedule/maintenance:** both fit.
- **Evidence:** PM brief PD-06.
- **Owner:** PM. **Status: OPEN.** **Blocks:** G2 (A02, B01).

### PD-07 — predict.py until a mapping is approved
- **Options:** (a) technical-only output (no verdict strings); (b) disable the CLI.
- **Status of option (a):** selected as the design direction in the PM instruction, but no written approval is recorded. A-001 is P1. It becomes P0 only if an old run directory exists on an operator machine; that needs a written operator attestation, and none is recorded.
- **A-009** (P1, unsafe model load in `predict.py`) handling options: (i) A05 in stretch; (ii) minimal fix inside A03 (~0.5 pd, needs PD-02); (iii) accepted risk in the release notes.
- **A-009 check [Verified]:** the traceability matrix shows A-009 → A05, **DEFERRED**, NOT STARTED. No accepted-risk record and no remediation approval exist.
- **Security/integrity:** (b) is safest; (a) keeps tooling.
- **Privacy:** none.
- **Cost/schedule/maintenance:** A03 MSR 1.0 pd either way.
- **Evidence:** PM brief PD-07; `M01_track_A_traceability_matrix.csv` row A-009.
- **Owner:** PM. **Status: OPEN.** Design direction (a) is noted. The A-009 handling and the operator attestation are missing. **Blocks:** G2 (A03).

### PD-10 — Duplicate identity key (B-001)
- **Options:** (a) declared image-hash index in `BallotPrivate`; (b) no image index, rely on commitment uniqueness.
- **Security/integrity:** neither stops a dishonest operator. (a) catches accidental resubmission but needs a supersede correction path.
- **Privacy:** (a) lets an image holder confirm recording via the hashed PDC key.
- **Cost/schedule/maintenance:** inside B01 3.5 pd.
- **Evidence:** PM brief PD-10.
- **Owner:** PM. **Status: OPEN.** **Blocks:** G2 (B01).

### PD-11 — Ledger migration and set semantics
- **Options:** (a) fresh test channel, new chaincode sequence, discard test state; (b) migration script. Also: the `refowner` transfer rule on supersede.
- **Security/integrity:** (a) avoids migration defects. No production data exists [Assumption per package].
- **Privacy:** (a) also discards existing PDC salts (`blockToLive: 0`).
- **Cost/schedule/maintenance:** (a) is simplest.
- **Evidence:** PM brief PD-11.
- **Owner:** PM. **Status: OPEN.** Fresh channel recommended; **not approved.** **Blocks:** G2 (B01, B02).

### PD-14 — Hex case rule
- **Options:** (a) lowercase only, reject others; (b) normalise to lowercase.
- **Security/integrity:** (a) is strict but changes Go behaviour (`hex.DecodeString` accepts uppercase). Applied inside Merkle it touches protected `merkle/merkle.go`, which is mapped to no WP. (b) is tolerant and keeps Python/Go parity.
- **Privacy:** none.
- **Cost/schedule/maintenance:** small.
- **Evidence:** PM brief PD-14.
- **Owner:** PM. **Status: OPEN.** Lowercase recommended; **not approved.** If (a) is applied in Merkle, PD-02 must add `merkle/merkle.go`. **Blocks:** G2 (B01, B05).

### PD-31 — Q-06 while B04 is deferred
- **Options:**
  - (a) accept as a Fabric property; Q-06 reported NOT_IMPLEMENTED;
  - (b) hash CIDs (≈ 1.0 pd, not in schedule);
  - (c) channel or ACL change (configuration; not authorised);
  - (d) endorsement targeting (client rule or configuration; not authorised).
- **Security/integrity and privacy:** raw CIDs and creator certificates are visible to all channel members, including Org1.
- **Cost/schedule/maintenance:** (a) costs nothing; (b) +1.0 pd.
- **Evidence:** PM brief PD-31.
- **Owner:** PM. **Status: OPEN** (Q-06 unconfirmed). **Blocks:** G2 for B04-FC, needed by 8 Jan (expected). Giving G2 on 21 Dec presupposes PD-31 by that date [CẦN PM XÁC NHẬN].

### PD-05 — Identity fields on the synthetic ballot template `[Legal confirmation needed]`
- **Options:** (a) accept for synthetic data only, document as a limit, forbid real ballots of this form; (b) mask the identity region before processing (code outside the template); (c) authorise a template change (breaks the preservation rule).
- **Security/integrity:** not affected.
- **Privacy:** A-006 — synthetic images draw name, birthdate and ID next to the marks.
- **Cost/schedule/maintenance:** (a) 0; (b) ≈ 0.5 pd.
- **Evidence:** PM brief PD-05; `draw_ballot_template` is protected and unchanged.
- **Owner:** PM + legal. **Status: LEGAL CONFIRMATION REQUIRED.** **Blocks:** G2 (A02), needed by 30 Dec (expected).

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
- **Blocks:** any real opening. The package does not list it as a G2 dependency. Whether A02 may build the mechanism without it is [CẦN PM XÁC NHẬN]. No legal rule is inferred here.

### FAB-Q04 — Deployment-level Q-04 on Hyperledger Fabric `[Unverified for this repo]`
- **Question:** once the **planned** B03-FC guards exist, could Org1 + Org2 deploy chaincode without them? The B03-FC guards are planned but **not implemented** (see PD-30); at `main` `9be8404` there are no guards to bypass, and the workflows are enabled.
- **Known paths:**
  1. the default MAJORITY `LifecycleEndorsement` policy would let Org1 + Org2 approve and commit a chaincode definition that lacks the planned guards;
  2. per-organisation chaincode packages under the endorsement policy `OutOf(2,'Org1MSP.peer','Org2MSP.peer','Org3MSP.peer')` (`modules/blockchain-ledger/network/deploy.sh:12`).
- **Options:** (a) record as a Phase 2 item / accepted limit; (b) require Org3 in the lifecycle policy (configuration change — not authorised).
- **Security/integrity:** chaincode cannot prevent either path.
- **Evidence:** no `configtx` is tracked in the repository. No Fabric network was run. Fabric documentation applicability to the declared 3.1.5 is DEFERRED (`PUBLICATION_CONTROL.md` §3).
- **Owner:** PM (+ network owner). **Status: NOT VERIFIABLE** with the current evidence.
- **Blocks:** no planning gate. It blocks any claim that Q-04 is guaranteed at deployment level, and any deployment-readiness PASS.

## Not changed by this register
- No authorisation flag changed (`acceptance_policy_approved`, `oof_selection_authorized`, `nested_oof_selection_implemented`).
- No training or OOF.
- No repository file edited (as of 2026-12-20, before PR #12 was published).
- All implementation tests NOT RUN.
