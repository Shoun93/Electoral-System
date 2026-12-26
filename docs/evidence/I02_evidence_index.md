# I02: evidence index of the release-scope tests

**đánh giá kỹ thuật trên dữ liệu giả lập**

> **Ghi chú 2026-12-26:** chỉ mục dưới đây là của commit `62f9999` và không được tạo lại; riêng cột *Limit* của T-XA-08 và T-XA-13 được sửa theo WP-B, kết quả đã ghi không đổi. Trên `main` `3cef7c1`: bản sao sạch cho 121 PASS, 0 FAIL, 9 NOT RUN; [lượt CI #163](https://github.com/Shoun93/Electoral-System/actions/runs/51862883643) thành công. Xem [release notes](../release/RELEASE_NOTES.md).

- Commit: `62f999988def89a522d296073d4a8e1b7428d380` (GitHub Actions PR merge commit for PR #52 head `26bf7632487aabed258d3b0670bc3b72c58c8a0d` on `main` `0ef20ed`)
- CI run: GitHub Actions workflow `Phase 1 unit tests`, run `51527596381`, job `i02-evidence` (`159245963010`)
- Environment: Linux x86_64, Python 3.11.18, go version go1.21.0 linux/amd64
- Data: synthetic data and fake models only. No training, no OOF, no real Fabric network.
- Result: 130 tests: 121 PASS, 0 FAIL, 0 SKIP, 0 MISSING, 9 NOT RUN.
- Commands and formatting: OK.

## Commands

| Log | Folder | Command | Exit code | SHA-256 of the log |
|---|---|---|---|---|
| `python.log` | `modules/ballot-validation-ai` | `python -m unittest discover -s tests -v` | 0 | `a65f4f36b75a0eebacf24dbc659b34055a6311a61a735e1f9c73867284496713` |
| `gofmt.log` | `modules/blockchain-ledger/chaincode/ballot` | `gofmt -l .` | 0 | `abca6487d93991b1d0a8ce6f040daa0e69bc3acb48a4666abaed20de348dab6e` |
| `govet.log` | `modules/blockchain-ledger/chaincode/ballot` | `go vet ./...` | 0 | `0eda0be214c25d82a05f056d0a4c7e74f161729d6ab2408c134981c86545c622` |
| `go.log` | `modules/blockchain-ledger/chaincode/ballot` | `go test -count=1 -v ./...` | 0 | `97e5812515018364ebbb7e4473c8bbe1f38878984f41c8e7475b8b72dec52898` |
| `tracked-files.log` | `.` | `git ls-files -z` | 0 | `d68859a3707532771f71a43bebb94dbcc89dc2a23889bbfbbccdf5023c064a8e` |

## Not run

| Test | WP | Reason |
|---|---|---|
| T-ACF-07 | B04-FC | Needs a Fabric host. The PM accepted this for the MSR (C-4, 2026-12-22 20:38) |
| T-ACF-10 | B04-FC | Needs a Fabric host. The PM accepted this for the MSR (C-4, 2026-12-22 20:38) |
| T-ACF-11 | B04-FC | Needs a Fabric host. The PM accepted this for the MSR (C-4, 2026-12-22 20:38) |
| T-CI-01 | I04 | Belongs to I04: needs the release-candidate tag |
| T-DCF-09 | B03-FC | Needs a Fabric host. The PM accepted this for the MSR (C-4, 2026-12-22 20:38) |
| T-DOC-01 | I03 | Belongs to I03, not started |
| T-DOC-02 | A06 | Belongs to A06, not started |
| T-XA-04 | A02 | No threshold: PD-32 is open. No metrics file is exported. The clauses that need no threshold were not run either |
| T-XA-12 | A02 | No threshold: PD-32 is open. No metrics file is exported |

## Executed

Tests with the prefix `go:` are in `go.log`. `tracked-files` and `temp-files` are checks of the runner (`tracked-files.log`). All others are in `python.log`.

| Test | WP | Level | Result | Executed as | Limit |
|---|---|---|---|---|---|
| T-ACF-01 | B04-FC | unit | PASS | `go:TestACF01ACF08OnlyApprovedFunctionsAndReturnTypes` |  |
| T-ACF-02 | B04-FC | static | PASS | `go:TestACF02NoHistoryRangeOrRichQuery` |  |
| T-ACF-03 | B04-FC | unit | PASS | `go:TestACF03GetBallotCommitReturnsCommitAndMSPOnly` |  |
| T-ACF-04 | B04-FC | unit | PASS | `go:TestACF04ACF06VerifyBallotRoleMatrix` |  |
| T-ACF-05 | B04-FC | unit | PASS | `go:TestACF05EventPayloadFields` | RecordBallot events name their own commitment; "no refs" means no list of the refs of a set |
| T-ACF-06 | B04-FC | unit | PASS | `go:TestACF04ACF06VerifyBallotRoleMatrix` |  |
| T-ACF-08 | B04-FC | unit | PASS | `go:TestACF01ACF08OnlyApprovedFunctionsAndReturnTypes` |  |
| T-ACF-09 | B04-FC | unit | PASS | `go:TestACF09NoClientIDInErrorsResultsOrEvents` | Finds plain text only, not an encoded or hashed identity |
| T-CON-01 | I01 | integration (fake models) | PASS | `test_contract.TestI01aContract.test_schema_file_states_the_approved_fields_t_con_01`<br>`test_contract.TestI01aContract.test_ac_01_valid_artifact_accepted_t_con_01`<br>`test_contract.TestI01aContract.test_ac_01_builder_output_meets_contract_t_con_01`<br>`test_contract.TestI01aContract.test_ac_04_ref_format_exact_t_con_01`<br>`test_contract.TestI01aContract.test_ac_05_count_and_size_t_con_01`<br>`test_contract.TestI01aContract.test_ac_06_order_rule_enforced_t_con_01`<br>`go:TestCON01SchemaFieldsAreTheAgreedOnes`<br>`go:TestCON01PythonBatchFeedsTheChaincode`<br>`go:TestCON01CON02InvalidBatchesRejected`<br>`go:TestCON01WhatTheChaincodeEnforcesItself`<br>`test_privacy.TestRunOutputs.test_t_xa_03_t_xa_10_batch_does_not_depend_on_input_order` | The contract check is hand-written; no JSON Schema validator runs |
| T-CON-02 | I01 | unit | PASS | `test_contract.TestI01aContract.test_ac_03_undeclared_field_rejected_t_con_02`<br>`go:TestCON01CON02InvalidBatchesRejected`<br>`test_contract.TestI01aContract.test_schema_file_states_the_approved_fields_t_con_01`<br>`go:TestCON01SchemaFieldsAreTheAgreedOnes` |  |
| T-DCF-01 | B03-FC | unit | PASS | `go:TestDCF01DCF02DCF03DCF15DisabledForEveryIdentity` |  |
| T-DCF-02 | B03-FC | unit | PASS | `go:TestDCF01DCF02DCF03DCF15DisabledForEveryIdentity` |  |
| T-DCF-03 | B03-FC | unit | PASS | `go:TestDCF01DCF02DCF03DCF15DisabledForEveryIdentity` |  |
| T-DCF-04 | B03-FC | unit | PASS | `go:TestDCF04DCF05DCF14DCF17LockIsOnlyForAnotherSupervisor` |  |
| T-DCF-05 | B03-FC | unit | PASS | `go:TestDCF04DCF05DCF14DCF17LockIsOnlyForAnotherSupervisor` |  |
| T-DCF-08 | B03-FC | unit | PASS | `go:TestDCF08DCF12GuardRunsBeforeAnyAccess`<br>`go:TestDCF08DCF16NoExportedFunctionClosesOrReplacesASet`<br>`go:TestACF01ACF08OnlyApprovedFunctionsAndReturnTypes` |  |
| T-DCF-12 | B03-FC | unit | PASS | `go:TestDCF08DCF12GuardRunsBeforeAnyAccess` | The static check reads main.go only |
| T-DCF-14 | B03-FC | unit | PASS | `go:TestDCF04DCF05DCF14DCF17LockIsOnlyForAnotherSupervisor` |  |
| T-DCF-15 | B03-FC | unit | PASS | `go:TestDCF01DCF02DCF03DCF15DisabledForEveryIdentity` |  |
| T-DCF-16 | B03-FC | unit | PASS | `go:TestDCF08DCF16NoExportedFunctionClosesOrReplacesASet`<br>`go:TestDN02RejectedCallsAttemptNoWrite` |  |
| T-DCF-17 | B03-FC | unit | PASS | `go:TestDCF04DCF05DCF14DCF17LockIsOnlyForAnotherSupervisor` |  |
| T-DN-01 | B01 | unit | PASS | `go:TestDN01UppercaseHexRejectedForEveryField` |  |
| T-DN-02 | B01 | unit | PASS | `go:TestDN02RejectedCallsAttemptNoWrite` |  |
| T-DN-03 | B01 | unit | PASS | `go:TestDN03NoSecretInErrorsEventsOrPublicState` |  |
| T-DN-04 | B01 | unit | PASS | `go:TestDN04DuplicateErrorsTellWhichSet` |  |
| T-DUP-01 | B01 | unit | PASS | `go:TestDUP01ReplayRejected` |  |
| T-DUP-02 | B01 | unit | PASS | `go:TestDUP02DeclaredImageDuplicateRejected`<br>`go:TestIMG01ImageHashNeverPublic` |  |
| T-DUP-03 | B01 | unit | PASS | `go:TestDUP03RefInSecondSetRejected` |  |
| T-DUP-05 | B01 | unit | PASS | `test_merkle_vectors.TestSharedVectors.test_t_dup_05b_other_case_rejected`<br>`go:TestDUP05aDUP13OtherCaseIsAFormatError` |  |
| T-DUP-11 | B01 | unit | PASS | `go:TestDUP11RefOwnedByOpenSetRejected` |  |
| T-DUP-12 | B01 | unit | PASS | `go:TestDUP12SameRefTwiceInOneRequest` |  |
| T-DUP-13 | B01 | unit | PASS | `go:TestDUP05aDUP13OtherCaseIsAFormatError` |  |
| T-FC-01 | A01 | unit | PASS | `test_units.TestSecretsStore.test_t_fc_01_key_unset` |  |
| T-FC-02 | A01 | unit | PASS | `test_units.TestSecretsStore.test_t_fc_02_t_fc_12_key_empty_or_blank` |  |
| T-FC-03 | A01 | unit | PASS | `test_units.TestSecretsStore.test_t_fc_03_t_fc_09_malformed_key_is_not_echoed` |  |
| T-FC-04 | A01 | integration (fake models) | PASS | `test_wiring.TestPreflight.test_t_fc_04_t_fc_09_key_checked_first` |  |
| T-FC-05 | A01 | unit | PASS | `test_units.TestSecretsStore.test_t_fc_05_fallback_key_file_is_ignored` |  |
| T-FC-06 | A01 | static | PASS | `test_ai_pipeline_privacy.TestA01SecretHandling.test_t_fc_06_no_fallback_key_code` |  |
| T-FC-07 | A01 | unit | PASS | `test_units.TestSecretsStore.test_t_fc_07_exclusive_create_and_mode`<br>`test_units.TestSecretsStore.test_t_fc_07_existing_file_is_never_replaced` | Final mode only; the moment of creation is not observed |
| T-FC-08 | A03 | unit | PASS | `test_verdict_separation.TestModelIntegrity.test_t_fc_08_changed_byte_in_any_model`<br>`test_verdict_separation.TestModelIntegrity.test_t_fc_08_swapped_files`<br>`test_verdict_separation.TestModelIntegrity.test_t_fc_08_models_of_an_older_run` |  |
| T-FC-09 | A01 | integration (fake models) | PASS | `test_units.TestSecretsStore.test_t_fc_03_t_fc_09_malformed_key_is_not_echoed`<br>`test_wiring.TestPreflight.test_t_fc_04_t_fc_09_key_checked_first` |  |
| T-FC-10 | A01 | unit | PASS | `test_units.TestSecretsStore.test_t_fc_10_path_inside_git_work_tree_refused` |  |
| T-FC-11 | A01 | integration (fake models) | PASS | `test_wiring.TestPipelineWiring.test_run_artifacts_feed_predict`<br>`temp-files` |  |
| T-FC-12 | A01 | unit | PASS | `test_units.TestSecretsStore.test_t_fc_02_t_fc_12_key_empty_or_blank` |  |
| T-IMG-01 | B01 | unit | PASS | `go:TestIMG01ImageHashNeverPublic` |  |
| T-IMG-02 | B01 | unit | PASS | `go:TestIMG02RejectedPseudoIDLeavesNoImageIndex` |  |
| T-LBL-01 | A03 | unit | PASS | `test_verdict_separation.TestVerdictSeparation.test_t_lbl_01_no_verdict_in_any_output`<br>`test_verdict_separation.TestVerdictSeparation.test_t_lbl_01_csv_and_console_of_cli`<br>`test_verdict_separation.TestVerdictSeparation.test_t_lbl_01_interactive_mode`<br>`test_verdict_separation.TestVerdictSeparation.test_t_lbl_01_help_and_docs_state_no_verdict` |  |
| T-LBL-02 | A03 | unit | PASS | `test_verdict_separation.TestVerdictSeparation.test_t_lbl_02_blank_never_counted_as_invalid` |  |
| T-LBL-03a | A03 | unit | PASS | `test_verdict_separation.TestVerdictSeparation.test_t_lbl_03a_registry_approved_without_mapping_stays_pending` |  |
| T-LBL-04 | A03 | unit | PASS | `test_verdict_separation.TestVerdictSeparation.test_t_lbl_04_unusable_mapping_stays_pending` | Guard only: no code reads a mapping table yet |
| T-LBL-08 | A03 | unit | PASS | `test_verdict_separation.TestVerdictSeparation.test_t_lbl_08_auto_classified_valid_is_not_a_verdict` |  |
| T-LBL-09 | A03 | unit | PASS | `test_verdict_separation.TestVerdictSeparation.test_t_lbl_09_annotation_text`<br>`test_verdict_separation.TestVerdictSeparation.test_t_lbl_09_colour_does_not_encode_a_verdict` |  |
| T-LBL-10 | A03 | unit | PASS | `test_verdict_separation.TestVerdictSeparation.test_t_lbl_10_summarize_prints_no_verdict`<br>`test_verdict_separation.TestVerdictSeparation.test_t_lbl_02_blank_never_counted_as_invalid` |  |
| T-LBL-11 | A03 | unit | PASS | `test_verdict_separation.TestVerdictSeparation.test_t_lbl_11_conflict_routes_to_review` |  |
| T-LS-01 | A01 | integration (fake models) | PASS | `test_wiring.TestPreflight.test_t_ls_01_results_dir_in_work_tree`<br>`test_wiring.TestPreflight.test_t_ls_01_runs_or_cache_linked_into_work_tree` |  |
| T-LS-02 | A01 | integration (fake models) | PASS | `test_wiring.TestLocalSecretControls.test_t_ls_02_t_ls_06_t_ls_08_modes` | Modes are read after the run, not at creation |
| T-LS-03 | A01 | integration (fake models) | PASS | `test_wiring.TestLocalSecretControls.test_t_ls_03_t_ls_09_temp_files_stay_inside` | Watches the temporary folder given to the run |
| T-LS-04 | A01, A02 | integration (fake models) | PASS | `test_wiring.TestPipelineWiring.test_run_artifacts_feed_predict` |  |
| T-LS-05 | A01 | unit | PASS | `test_units.TestSecretsStore.test_t_ls_05_configured_paths`<br>`tracked-files` |  |
| T-LS-06 | A01 | integration (fake models) | PASS | `test_wiring.TestLocalSecretControls.test_t_ls_02_t_ls_06_t_ls_08_modes` |  |
| T-LS-07 | A01 | integration (fake models) | PASS | `test_verdict_separation.TestVerdictSeparation.test_t_ls_07_existing_csv_is_refused`<br>`test_wiring.TestPredictOutputs.test_t_ls_07_in_tree_targets_refused_before_any_write`<br>`test_wiring.TestPredictOutputs.test_t_ls_07_outside_targets_are_private`<br>`test_wiring.TestPredictOutputs.test_t_ls_07_loose_annotated_directory_refused`<br>`test_wiring.TestPredictOutputs.test_t_ls_07_existing_annotated_file_not_overwritten`<br>`test_wiring.TestPredictOutputs.test_t_ls_07_csv_never_replaces_other_files`<br>`test_wiring.TestPredictOutputs.test_t_ls_07_failed_write_leaves_no_partial_file`<br>`test_wiring.TestPredictOutputs.test_t_ls_07_csv_created_during_the_run_is_kept` |  |
| T-LS-08 | A01 | integration (fake models) | PASS | `test_wiring.TestPreflight.test_t_ls_08_processed_npz_in_work_tree`<br>`test_wiring.TestLocalSecretControls.test_t_ls_02_t_ls_06_t_ls_08_modes` |  |
| T-LS-09 | A01 | integration (fake models) | PASS | `test_wiring.TestLocalSecretControls.test_t_ls_03_t_ls_09_temp_files_stay_inside` |  |
| T-MOD-01 | A03 | unit | PASS | `test_verdict_separation.TestModelIntegrity.test_t_mod_01_code_in_checkpoint_is_not_run` |  |
| T-MOD-02 | A03 | unit | PASS | `test_verdict_separation.TestModelIntegrity.test_t_mod_02_joblib_hash_mismatch` |  |
| T-MOD-03 | A03 | unit | PASS | `test_verdict_separation.TestModelIntegrity.test_t_mod_03_missing_entry_block_or_manifest` |  |
| T-MRK-01 | B05 | unit | PASS | `test_merkle_vectors.TestSharedVectors.test_t_mrk_01_t_mrk_05_valid_roots`<br>`test_merkle_vectors.TestSharedVectors.test_t_mrk_01_t_mrk_02_malformed_rejected`<br>`go:TestSharedVectorsValid`<br>`go:TestSharedVectorsRejected`<br>`go:TestEmptyIsRejected`<br>`go:TestRejectsUppercaseHex` |  |
| T-MRK-02 | B05 | unit | PASS | `test_merkle_vectors.TestSharedVectors.test_t_mrk_02_duplicate_leaves`<br>`test_merkle_vectors.TestSharedVectors.test_t_mrk_01_t_mrk_02_malformed_rejected`<br>`go:TestSharedVectorsValid`<br>`go:TestSharedVectorsRejected` |  |
| T-MRK-05 | B05 | unit | PASS | `test_merkle_vectors.TestSharedVectors.test_t_mrk_01_t_mrk_05_valid_roots`<br>`go:TestSharedVectorsValid` |  |
| T-OS-01 | A02 | integration (fake models) | PASS | `test_opening_store.TestFakeRun.test_t_os_01_t_os_02_t_os_03_t_os_07` |  |
| T-OS-02 | A02 | integration (fake models) | PASS | `test_opening_store.TestFakeRun.test_t_os_01_t_os_02_t_os_03_t_os_07` |  |
| T-OS-03 | A02 | integration (fake models) | PASS | `test_opening_store.TestFakeRun.test_t_os_01_t_os_02_t_os_03_t_os_07`<br>`test_privacy.TestRunOutputs.test_t_sec_02_t_priv_02_t_priv_08_independent_orders` |  |
| T-OS-04 | A02 | unit | PASS | `test_opening_store.TestReadAndWrite.test_t_os_04_wrong_or_missing_key` |  |
| T-OS-05 | A02 | unit | PASS | `test_opening_store.TestReadAndWrite.test_t_os_05_modified_ciphertext` |  |
| T-OS-06 | A02 | unit | PASS | `test_opening_store.TestReadAndWrite.test_t_os_06_schema` |  |
| T-OS-07 | A02 | integration (fake models) | PASS | `test_opening_store.TestFakeRun.test_t_os_01_t_os_02_t_os_03_t_os_07` | log.txt holds label names in totals, so a label is searched for in the report only |
| T-OS-08 | A02 | unit | PASS | `test_opening_store.TestReadAndWrite.test_t_os_08_t_os_15_written_once_private_outside_git` |  |
| T-OS-09 | A02 | unit | PASS | `test_opening_store.TestReadAndWrite.test_t_os_09_restored_backup` | The restore is a file copy made by the test |
| T-OS-10 | A02 | unit | PASS | `test_opening_store.TestCustody.test_t_os_10_erase_one_run` |  |
| T-OS-11 | A02 | unit | PASS | `test_opening_store.TestVerification.test_t_os_11_one_broken_check_per_variant` | v6 changes conf only, not pred or salt |
| T-OS-12 | A02 | integration (fake models) | PASS | `test_privacy.TestRunOutputs.test_t_xa_16_t_os_12_every_ref_opens_from_the_store` |  |
| T-OS-13 | A02 | unit | PASS | `test_opening_store.TestCustody.test_t_os_13_handover` |  |
| T-OS-14 | A02 | unit | PASS | `test_opening_store.TestSingleOpening.test_t_os_14_shows_and_logs_the_minimum`<br>`test_opening_store.TestSingleOpening.test_t_os_14_refusals_never_repeat_the_input` |  |
| T-OS-15 | A02 | unit | PASS | `test_opening_store.TestReadAndWrite.test_t_os_08_t_os_15_written_once_private_outside_git`<br>`test_opening_store.TestReadAndWrite.test_t_os_15_missing_or_foreign_key_record` | The second write is refused by the check on the data file; the missing-record case does not look for plaintext files |
| T-OS-16 | A02 | unit | PASS | `test_opening_store.TestCustody.test_t_os_16_old_record_kept_when_the_new_one_fails` |  |
| T-PRIV-01 | A02 | integration (fake models) | PASS | `test_privacy.TestInventory.test_t_priv_01_t_priv_09_t_xa_14_every_file_is_classified`<br>`test_privacy.TestInventory.test_unknown_files_are_refused` |  |
| T-PRIV-02 | A02 | integration (fake models) | PASS | `test_privacy.TestRunOutputs.test_t_sec_02_t_priv_02_t_priv_08_independent_orders`<br>`test_privacy.TestRunOutputs.test_t_xa_03_t_xa_10_batch_does_not_depend_on_input_order` |  |
| T-PRIV-03 | A02 | integration (fake models) | PASS | `test_privacy.TestExport.test_t_xa_01_t_xa_05_t_xa_07_t_priv_03_t_priv_04_allowlist`<br>`test_privacy.TestRunOutputs.test_no_source_identifier_in_any_output` |  |
| T-PRIV-04 | A02 | integration (fake models) | PASS | `test_privacy.TestExport.test_t_xa_01_t_xa_05_t_xa_07_t_priv_03_t_priv_04_allowlist`<br>`test_privacy.TestInventory.test_t_priv_01_t_priv_09_t_xa_14_every_file_is_classified` | No SHAREABLE CSV file exists, so the rule has nothing to act on |
| T-PRIV-05 | A02 | integration (fake models) | PASS | `test_privacy.TestPredictPrivacy.test_t_sec_04_t_priv_05_no_source_name_in_csv_console_or_image_names` |  |
| T-PRIV-06 | A02 | integration (fake models) | PASS | `test_privacy.TestRunOutputs.test_no_source_identifier_in_any_output` |  |
| T-PRIV-07 | A02 | integration (fake models) | PASS | `test_privacy.TestRunOutputs.test_no_source_identifier_in_any_output`<br>`test_privacy.TestPredictPrivacy.test_t_priv_07_no_option_creates_a_file_map`<br>`test_privacy.TestPredictPrivacy.test_t_sec_04_t_priv_05_no_source_name_in_csv_console_or_image_names` | No filename map exists; options of main.py and config are not checked |
| T-PRIV-08 | A02 | integration (fake models) | PASS | `test_privacy.TestRunOutputs.test_t_sec_02_t_priv_02_t_priv_08_independent_orders`<br>`test_privacy.TestRunOutputs.test_no_source_identifier_in_any_output` |  |
| T-PRIV-09 | A02 | integration (fake models) | PASS | `test_privacy.TestInventory.test_t_priv_01_t_priv_09_t_xa_14_every_file_is_classified` |  |
| T-REC-01 | B05 | unit | PASS | `test_merkle_vectors.TestReconcile.test_t_rec_01_clean_and_deterministic` |  |
| T-REC-02 | B05 | unit | PASS | `test_merkle_vectors.TestReconcile.test_t_rec_02_missing_ballot_record` |  |
| T-REC-03 | B05 | unit | PASS | `test_merkle_vectors.TestReconcile.test_t_rec_03_tampered_root` |  |
| T-REC-04 | B05 | unit | PASS | `test_merkle_vectors.TestReconcile.test_t_rec_04_reversed_refs` |  |
| T-REC-05 | B05 | unit | PASS | `test_merkle_vectors.TestReconcile.test_t_rec_05_schema_version` |  |
| T-REC-06 | B05 | unit | PASS | `test_merkle_vectors.TestReconcile.test_t_rec_06_no_client_identity_in_output` |  |
| T-REC-07 | B05 | unit | PASS | `test_merkle_vectors.TestReconcile.test_t_rec_07_stored_order_not_sorted_order` |  |
| T-SEC-01 | A02 | integration (fake models) | PASS | `test_privacy.TestRunOutputs.test_no_source_identifier_in_any_output`<br>`test_privacy.TestInventory.test_t_priv_01_t_priv_09_t_xa_14_every_file_is_classified` |  |
| T-SEC-02 | A02 | integration (fake models) | PASS | `test_privacy.TestRunOutputs.test_t_sec_02_t_priv_02_t_priv_08_independent_orders` |  |
| T-SEC-03 | A02 | integration (fake models) | PASS | `test_privacy.TestRunOutputs.test_no_source_identifier_in_any_output`<br>`test_privacy.TestInventory.test_t_priv_01_t_priv_09_t_xa_14_every_file_is_classified` |  |
| T-SEC-04 | A02 | integration (fake models) | PASS | `test_privacy.TestPredictPrivacy.test_t_sec_04_t_priv_05_no_source_name_in_csv_console_or_image_names` |  |
| T-SEC-05 | A02 | integration (fake models) | PASS | `test_privacy.TestRunOutputs.test_no_source_identifier_in_any_output` |  |
| T-SEC-08 | A06, I02 | static | PASS | `tracked-files` | Run on the tested commit, not on a release candidate |
| T-XA-01 | A02 | integration (fake models) | PASS | `test_privacy.TestExport.test_t_xa_01_t_xa_05_t_xa_07_t_priv_03_t_priv_04_allowlist` |  |
| T-XA-02 | A02 | integration (fake models) | PASS | `test_privacy.TestExport.test_t_xa_02_t_xa_06_no_join_beyond_the_commitment` |  |
| T-XA-03 | A02 | integration (fake models) | PASS | `test_privacy.TestRunOutputs.test_t_xa_03_t_xa_10_batch_does_not_depend_on_input_order`<br>`test_privacy.TestInventory.test_t_priv_01_t_priv_09_t_xa_14_every_file_is_classified` |  |
| T-XA-05 | A02 | integration (fake models) | PASS | `test_privacy.TestExport.test_t_xa_01_t_xa_05_t_xa_07_t_priv_03_t_priv_04_allowlist` |  |
| T-XA-06 | A02 | integration (fake models) | PASS | `test_privacy.TestExport.test_t_xa_02_t_xa_06_no_join_beyond_the_commitment` | That the link is by design is stated in documents, not tested |
| T-XA-07 | A02 | integration (fake models) | PASS | `test_privacy.TestExport.test_t_xa_01_t_xa_05_t_xa_07_t_priv_03_t_priv_04_allowlist` | Checks the contract text only; no submission layer exists |
| T-XA-08 | A02 | integration (fake models) | PASS | `test_privacy.TestRunOutputs.test_no_source_identifier_in_any_output` | Pipeline run only. predict.py prints the label and confidence of each ballot only with --synthetic-debug-console (synthetic data only; printing accepted by the PM, 2026-12-23 22:14). A predicted label alone is not searched for, because totals per label are printed |
| T-XA-09 | A02 | integration (fake models) | PASS | `test_privacy.TestExport.test_t_xa_09_audit_evidence_stays_in_place`<br>`test_privacy.TestInventory.test_t_priv_01_t_priv_09_t_xa_14_every_file_is_classified` |  |
| T-XA-10 | A02 | integration (fake models) | PASS | `test_privacy.TestRunOutputs.test_t_xa_03_t_xa_10_batch_does_not_depend_on_input_order`<br>`test_contract.TestI01aContract.test_ac_09_stated_root_matches_sorted_refs` | No ledger view with batch:<id>.root |
| T-XA-11 | A02 | integration (fake models) | PASS | `test_privacy.TestRunOutputs.test_t_xa_11_order_does_not_come_from_the_seed`<br>`test_privacy.TestRunOutputs.test_t_sec_02_t_priv_02_t_priv_08_independent_orders` |  |
| T-XA-13 | A02 | integration (fake models) | PASS | `test_privacy.TestRunOutputs.test_t_xa_13_run_output_is_the_same_for_other_boxes`<br>`test_privacy.TestPredictPrivacy.test_t_xa_13_console_is_the_same_for_other_boxes`<br>`test_privacy.TestPredictPrivacy.test_t_xa_13_marked_boxes_are_not_printed`<br>`test_privacy.TestExport.test_t_xa_01_t_xa_05_t_xa_07_t_priv_03_t_priv_04_allowlist` | With --synthetic-debug-console the console shows the number of marked boxes; for 0 or 5 this gives the whole list |
| T-XA-14 | A02 | integration (fake models) | PASS | `test_privacy.TestInventory.test_t_priv_01_t_priv_09_t_xa_14_every_file_is_classified`<br>`test_privacy.TestInventory.test_unknown_files_are_refused` | The test checks the class of each file. The field list is a document made once on 0acaa77 (evidence/wp-a02/artifact-inventory.txt) |
| T-XA-15 | A02 | integration (fake models) | PASS | `test_privacy.TestPredictPrivacy.test_t_xa_15_no_annotated_image_unless_requested`<br>`test_privacy.TestPredictPrivacy.test_t_sec_04_t_priv_05_no_source_name_in_csv_console_or_image_names` |  |
| T-XA-16 | A02 | integration (fake models) | PASS | `test_privacy.TestRunOutputs.test_t_xa_16_t_os_12_every_ref_opens_from_the_store`<br>`test_privacy.TestRunOutputs.test_t_sec_02_t_priv_02_t_priv_08_independent_orders` |  |

## Additional executed tests (outside MSR-130)

These 265 tests ran in the same `python.log` / `go.log` execution outside the locked 130-test MSR table (e.g. post-MSR work packages).

| Module | Total | PASS | FAIL | SKIP |
|---|---|---|---|---|
| `go` | 36 | 36 | 0 | 0 |
| `test_ai_pipeline_privacy` | 9 | 9 | 0 | 0 |
| `test_contract` | 5 | 5 | 0 | 0 |
| `test_merkle_vectors` | 11 | 11 | 0 | 0 |
| `test_model_provenance` | 29 | 29 | 0 | 0 |
| `test_opening_store` | 31 | 31 | 0 | 0 |
| `test_phase1` | 22 | 22 | 0 | 0 |
| `test_phase12` | 19 | 19 | 0 | 0 |
| `test_privacy` | 6 | 6 | 0 | 0 |
| `test_r10_ballot_image` | 6 | 6 | 0 | 0 |
| `test_reason_codes` | 15 | 15 | 0 | 0 |
| `test_registry_chain` | 9 | 9 | 0 | 0 |
| `test_rule_status` | 8 | 8 | 0 | 0 |
| `test_rule_wiring` | 7 | 7 | 0 | 0 |
| `test_supply_chain` | 2 | 2 | 0 | 0 |
| `test_training_gates` | 6 | 6 | 0 | 0 |
| `test_units` | 36 | 36 | 0 | 0 |
| `test_verdict_separation` | 3 | 3 | 0 | 0 |
| `test_wiring` | 5 | 5 | 0 | 0 |
