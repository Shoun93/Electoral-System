# PM decision briefs — open items (Workstream C)

Recorded Sun 2026-12-20 17:35 +07:00. B′ needed the start-of-work decisions **by the end of Mon 21 Dec 2026** (historical deadline, now passed). Full records: `FINAL_OPEN_DECISION_REGISTER.md`.

**Update 2026-12-22 (documentation only).** The briefs below are the planning team's assessment of 20 Dec 2026. The PM decided the following later (instructions received 2026-12-21 19:13 +07:00, 2026-12-22 00:53 +07:00 and 2026-12-22 17:51 +07:00):
- **G1 = APPROVED WITH CONDITIONS** under PD-03 Option C. This is planning readiness only.
- **G2 = NOT APPROVED.** G2-5 and G2-6 remain OPEN. PD-05 and PD-31 are not G2 prerequisites. A02 must not start without PD-05 legal confirmation, and B04-FC must not start without a written PD-31 decision.
- **PD-03 = Option C**, for research and synthetic data in Phase 1 only. This selection does not prove compliance with Q-11. **Q-11 compliance remains unresolved:** no verified PM record states whether PDC satisfies Q-11 [CẦN PM XÁC NHẬN]. L-001 remains an OPEN, unresolved residual risk.
- **Image filenames** must be removed from CSV output (PD-03 condition 3; A-003, A02): NOT IMPLEMENTED.
- **Real election images or data** must not be used before legal confirmation under Q-12 and the salt-custody upgrade to an external secret manager/KMS or custody separation. Q-12: `[LEGAL CONFIRMATION REQUIRED] — Cấm sử dụng ảnh/dữ liệu bầu cử thật trước khi có kết luận pháp lý; toàn bộ kiểm thử hiện tại chỉ chạy trên dữ liệu giả lập.`
- **A01** (fail-closed handling of a missing or empty `BALLOT_SALT_KEY`; removal of the unsafe local fallback key): Required before A01 acceptance — code merged to `main` in PR #13 (`844e22d`, 2026-12-22); NOT ACCEPTED. No PD-02 authorisation is recorded.
- **PD-02 remains OPEN.** I01 has zero protected files, stays outside the PD-02 authorisation list and needs no separate protected-file authorisation. This is not implementation permission.
- **No WP is authorised.**
- **Schedule:** the 22 Dec start milestone is MISSED under the old B′ model, and the old B′ dates are historical. A replacement schedule exists only as a proposal: PROPOSAL — NOT APPROVED BY PM.
- **Second update, PM decisions received 2026-12-22 19:31, 20:08 and 20:10 +07:00** (record: `PM_DECISION_RECORD_DESIGN_NOTE_B01_2026-12-22.md`, external archive): the ledger design note B01, revision 3, is APPROVED as design baseline. PD-04, PD-06, PD-07, PD-10, PD-11 and PD-14 = option (a). A-009 is to be fixed inside A03 (+0.5 person-day). None of this is a G2 approval, a PD-02 authorisation or a start instruction.
- **Notice, 2026-12-22:** PR #13 merged code labelled I01a, A01, A02 and an opening store to `main` (`844e22d`, 19:31 +07:00). It changes the protected files `main.py` and `src/secrets_store.py`. No G2 approval, PD-02 authorisation, PD-05 legal confirmation or start instruction for it is recorded in these documents. The merge is not an acceptance. Its disposition needs a PM decision [CẦN PM XÁC NHẬN].

The seven PD-03 conditions and the full records are in `FINAL_OPEN_DECISION_REGISTER.md`.

Each "Recommendation" below is the planning team's proposal. **None is an approval.** A decision counts only when the PM (or legal owner) records it in writing.

Already approved (PM instruction received 20 Dec 2026): **PD-01 = B-Defer**, **PD-23 = B′ planning baseline**, **PD-30 = option (b) fail-closed default** (planning decision; the B03-FC remediation is not implemented, and the affected workflows are enabled on `main`, read at `9be8404`; chaincode unchanged at `844e22d`). No further action is needed on these, except the staffing confirmation in brief 10.

| # | ID | What the PM must decide | Options | Recommendation (not approved) | Effect if not decided by end of 21 Dec (historical deadline) |
|---|---|---|---|---|---|
| 1 | PD-02 | Written per-WP authorisation for protected files | (a) per-WP for MSR WPs; (b) none; (c) other mapping | (a), one written authorisation per WP: A01, A02, A03 (MSR: `predict.py` only), B01, B03-FC, B04-FC, B05. Since 2026-12-22: A01 also covers the `results_dir` and `processed_npz` lines of `config.yaml`; `merkle/merkle.go` is not needed | No MSR WP can start; RC slips day for day |
| 2 | PD-03 — **DECIDED: Option C**, with conditions (2026-12-21/22) | Salt custody / Q-11 interpretation | A / B / C | As of 20 Dec: PM interpretation needed. A/B miss B′ (B07 ≥ 2.0 pd). C requires the PM ruling that PDC is "off-ledger", with B-014 recorded as a privacy risk. The PM later selected C; no verified PM record of that ruling exists, so Q-11 compliance remains unresolved | Closed. Historical effect (20 Dec): "G1 cannot be assessed as approved" |
| 3 | PD-04 — **DECIDED: (a)** (2026-12-22) | Salt key source; locations of key records, ciphertext, derived data | (a) env var now, KMS Phase 2; (b) KMS/HSM now | (a), with all secret paths outside the git work tree | Closed. Historical effect (20 Dec): "A01 cannot start" |
| 4 | PD-06 — **DECIDED: (a)** (2026-12-22) | `image_sha256` in commitment; filename↔pseudo_id map | (a) keep in PDC; (b) drop | (a); no filename↔pseudo_id map | Closed. Historical effect (20 Dec): "A02/B01 scope ambiguous" |
| 5 | PD-07 — **DECIDED: (a)** (2026-12-22) | `predict.py` output until a mapping is approved; A-009 handling | (a) technical-only; (b) disable CLI. A-009: (i) A05 stretch, (ii) fix in A03, (iii) accepted risk | (a). The PM chose A-009 option (ii). **Still missing: the operator attestation (no old run directory)** | Open for the attestation only. Historical effect (20 Dec): "A03 cannot start" |
| 6 | PD-10 — **DECIDED: (a)** (2026-12-22) | Duplicate identity key | (a) declared image index; (b) none | As of 20 Dec: "PM choice; (a) needs a supersede correction path". The PM chose (a) for synthetic data only and accepted that no correction path exists for a wrongly recorded image | Closed. Historical effect (20 Dec): "B01 design note incomplete" |
| 7 | PD-11 — **DECIDED: (a)** (2026-12-22) | Ledger migration; `refowner` rule | (a) fresh channel; (b) migration script | (a) fresh test channel. In B03, refs not carried over on supersede are released | Closed. Historical effect (20 Dec): "B01/B02 cannot start" |
| 8 | PD-14 — **DECIDED: (a)** (2026-12-22) | Hex case rule | (a) lowercase only; (b) normalise | (a) lowercase (strict), in `requireHex`; `merkle.go` unchanged | Closed. Historical effect (20 Dec): "B01/B05 cannot start" |
| 9 | G1 / G2 | Gate decisions | approve / approve with conditions / not approve | See `G1_G2_FINAL_REASSESSMENT.md`: **G1 is APPROVED WITH CONDITIONS; G2 is NOT APPROVED.** Historical status on 20 Dec: both assessed NOT APPROVED | Work cannot start |
| 10 | PD-23 follow-up | Confirm the staffing assumptions in the B′ baseline | confirm / change | As of 20 Dec: "Confirm in writing: Member 1 reallocation, 0.7 FTE per member, start 22 Dec". The 22 Dec start is now MISSED, so a new schedule decision is also needed | G2-6 stays OPEN |
| 11 | G2-1 | Approve or correct the draft definitions of the new and changed MSR tests (`MSR_TEST_SPEC_ADDENDUM_2026-12-22.md`, external archive) | approve / correct | PROPOSED, NOT APPROVED, NOT RUN | Added 2026-12-22. G2-1 stays unconfirmed |

Later needed-by dates (expected scenario of the old B′ model; historical, new dates need a PM scheduling decision):

| ID | Owner | Needed by | Action |
|---|---|---|---|
| PD-05 `[Legal confirmation needed]` | PM + legal | 30 Dec (A02 start) | Legal confirmation on identity fields in synthetic images. Options: (a) synthetic-only limit; (b) mask the identity region; (c) template change — breaks the preservation rule. Start gate for A02, not a G2 prerequisite |
| PD-31 | PM | 8 Jan (B04-FC start) | Q-06 option. Start gate: B04-FC must not start without a written PD-31 decision. Not a G2 prerequisite (PM, 2026-12-21/22). Historical note (20 Dec): "Giving G2 on 21 Dec presupposes this date [CẦN PM XÁC NHẬN]" |
| PD-32 `[Legal confirmation needed]` | PM + legal | 14 Jan (I03 start) | Retention periods, small-cell threshold, AUDIT_RESTRICTED readers |
| LB-OPEN `[Legal confirmation needed]` | legal + PM | before any real opening | Legal basis and reason codes for opening a commitment; state whether A02 may build the mechanism before it [CẦN PM XÁC NHẬN]. An implementation was merged in PR #13 (`844e22d`) before this question was answered |
| FAB-Q04 | PM + network owner | before any deployment-readiness claim | Record as a Phase 2 item or accepted limit. Q-04 is not claimed at deployment level |

Boundary: approving any item above does not authorise implementation, commits, pushes, PRs or deployment. Each of those needs its own explicit PM instruction.
