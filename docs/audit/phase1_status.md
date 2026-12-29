# Phase 1 — implementation status and governance

## Scope

This records code safeguards. It does not claim model acceptance, Independent Test
validation, or completion of later Blockchain, deployment, or MLOps work.

> **Note 2026-12-26 (WP-D2; implemented, PM acceptance pending):** the sentences below that say nested group-aware
> selection is not implemented are out of date. `nested_group_oof` exists in `src/decision.py`. It is locked by the
> same three flags, `main.py` does not call it, and it was never run on project data. Flat OOF selection stays disabled.

> **Note 2026-12-27 (WP-N):** "`main.py` does not call it" in the note above is out of date. Since WP-H `main.py` calls
> `nested_group_oof` and then `select_final`. Both stay locked by the same three flags and were never run on project data.
> The comment on flat OOF selection in `configs/config.yaml` ("nested group-aware protocol is not implemented") and the
> first lock message in `main.py` (PM has not approved the INVALID definition and the thresholds) are also out of date.
> They are left unchanged on purpose (protected files).

## Implemented safeguards

- Group-aware Train/Validation split validates required fields, dimensions, group
  IDs, partition names, non-empty partitions, and disjointness across all splits.
- Leakage metadata is computed from actual checks, not hard-coded PASS.
- Decision metrics separate automatic invalid recall, invalid referral rate, and
  referral-inclusive invalid interception. PENDING_REVIEW is never automatic detection.
- INVALID membership is an explicit policy input. No implicit y != VALID rule;
  BLANK semantics are not inferred.
- Zero denominators are undefined (null), not silently replaced by one or zero.
- Acceptance and threshold selection fail closed until PM policy approval and
  separate OOF authorization are recorded. Legacy flat-OOF grid search is disabled
  because it reuses selection predictions for reporting; nested group-aware selection
  is not implemented.
  *(Note 2026-12-27: the last clause is out of date, see the note of 2026-12-27 above. The legacy flat grid search stays
  disabled.)*
- CNN probability cache includes data/split/group/label arrays, training config,
  checkpoint checksum, seed, folds, and schema version. Writes are atomic.
- Observed Test is descriptive only, not a model/threshold selection or acceptance set.
- Regression tests cover leakage, malformed inputs, referral metrics, zero
  denominators, policy gates, and cache invalidation.

- Invalid → Valid Auto (R1, R2, Clopper–Pearson one-sided 95%) requires explicit invalid labels.
  Ground truth is the morphological label, not legal_label: descriptive only.
- The out-of-box stray-mark image rule (src/stray_rule.py) only adds a PENDING_REVIEW flag. It is not trained and has
  no selected threshold. It replaced the StrayNet CNN after the run of 2026-12-28. Full run with the
  rule (2026-12-29): coverage and selective risk limits NOT met on the outer folds (docs/evidence/RUN_2026-12-29.md).
- Each run writes to results/runs/<run_id>/ with a manifest; Observed Test reads are registered
  and never marked independent. predict.py loads models and thresholds from the latest completed run.
- Wiring main.py to predict.py is tested with stubbed training/OOF only.

## Decisions still blocking final acceptance

> **Note 2026-12-27 (WP-N):** the numbered list below is kept as history. The PM decided D-18 and D-18b on 2026-12-26
> (records in the internal archive), **for synthetic data only; this is not a legal conclusion and not a model
> acceptance**:
>
> - Item 1 (PM-03): the technical screening set for INVALID is `erased`, `wrong_mark`, `multi_mark`; `blank` is reported
>   separately.
> - Item 2 (PM-01 / PM-06): NFR-10 is screening recall >= 0.98. The two other limits are coverage >= 0.72 and
>   selective risk <= 0.02. Coverage 0.80 and 0.34 are still not approved.
> - Item 3 (PM-04): the estimand is the macro-F1 difference between the hybrid model and the handcrafted C4.5 on outer
>   OOF of Train, bootstrap over groups, 95%, 2000 draws, seed 42. The Clopper-Pearson estimand is left empty. D-18 states
>   no minimum number of groups and no higher-level clustering.
> - Item 5 (WP-05A): nested group-aware selection exists and is locked.
>
> `configs/config.yaml` holds only `selective_risk_max` of this policy; the other entries are null and the three flags are
> false. **Still open:** written permission to run training and OOF, Independent Test (PM-10), and the legal meaning of
> INVALID and BLANK `[LEGAL CONFIRMATION REQUIRED]`.

1. PM-03: approve INVALID label semantics. BLANK remains unresolved; do not
   assume it maps to PENDING_REVIEW or INVALID.
2. PM-01 / PM-06: approve numeric targets. Coverage 0.80 and 0.34 are not approved.
   NFR-10 0.98 remains a referenced target pending PM confirmation of its role.
3. PM-04: finalize CI estimands, weighting, minimum groups, bootstrap method and
   replicate count, and higher-level clustering. No unapproved CI is generated.
4. PM-10: Independent Test acceptance remains BLOCKED without independent source
   and governance.
5. WP-05A: OOF is not run by default; separate explicit PM approval is required.
   Flat OOF grid selection is disabled; nested group-aware selection remains unimplemented.
6. Runtime: Python environment must be validated before model training.

## Commands

Run deterministic unit tests from modules/ballot-validation-ai:

    python -m unittest discover -s tests -v

The main training pipeline is intentionally blocked until both business policy
and separate OOF authorization are approved. It does not generate a dataset
automatically. Dataset generation, training, OOF, and Observed Test evaluation
are not part of the unit-test command.

## Status terminology

- PASS: code-level check executed and succeeded.
- BLOCKED: a source, policy, authorization, or runtime prerequisite is missing.
- NOT RUN: no execution evidence exists.
- Observed Test: previously viewed partition for descriptive internal evaluation;
  it is not an Independent Test.
