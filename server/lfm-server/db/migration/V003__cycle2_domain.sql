-- Phase 2 §3.2/§3.3, §9 쟁점-01·05·06·07; P1/P2/P3/P4/P6/P8.
-- MySQL 8.0+, UUID는 CHAR(36).
CREATE TABLE preprocess_contract (
 contract_id CHAR(36) PRIMARY KEY, contract_version VARCHAR(64) NOT NULL UNIQUE,
 spec_json JSON NOT NULL, spec_hash CHAR(64) NOT NULL UNIQUE,
 state ENUM('draft','frozen','deprecated') NOT NULL, created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
-- Phase 2 §3.2, P1/P2/P8: 불변 학습 manifest.
CREATE TABLE dataset_snapshot (
 snapshot_id CHAR(36) PRIMARY KEY, manifest_hash CHAR(64) NULL UNIQUE,
 state ENUM('draft','validating','frozen','blocked') NOT NULL, split_seed INT NOT NULL,
 config_version_id CHAR(36) NOT NULL, preprocess_contract_id CHAR(36) NOT NULL,
 class_map_hash CHAR(64) NOT NULL, item_count INT NOT NULL DEFAULT 0,
 created_by CHAR(36) NOT NULL, created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), state_changed_at DATETIME(6) NOT NULL,
 CONSTRAINT fk_ds_config FOREIGN KEY(config_version_id) REFERENCES dynamic_config_version(version_id),
 CONSTRAINT fk_ds_contract FOREIGN KEY(preprocess_contract_id) REFERENCES preprocess_contract(contract_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
-- Phase 2 §3.2, P1/P8.
CREATE TABLE dataset_snapshot_item (
 item_id CHAR(36) PRIMARY KEY, snapshot_id CHAR(36) NOT NULL, image_id CHAR(36) NOT NULL,
 assignment_id CHAR(36) NOT NULL, split ENUM('train','validation','test') NOT NULL, item_hash CHAR(64) NOT NULL,
 UNIQUE KEY uk_dsi_hash(snapshot_id,item_hash), KEY ix_dsi_split(snapshot_id,split),
 FOREIGN KEY(snapshot_id) REFERENCES dataset_snapshot(snapshot_id), FOREIGN KEY(image_id) REFERENCES image_object(image_id),
 FOREIGN KEY(assignment_id) REFERENCES class_assignment(assignment_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
-- Phase 2 §3.2, P1.
CREATE TABLE model_meta (
 model_meta_id CHAR(36) PRIMARY KEY, artifact_hash CHAR(64) NOT NULL, preprocess_contract_id CHAR(36) NOT NULL,
 preprocess_contract_hash CHAR(64) NOT NULL, class_map_hash CHAR(64) NOT NULL, runtime_requirements JSON NOT NULL,
 created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), KEY ix_mm_artifact(artifact_hash),
 FOREIGN KEY(preprocess_contract_id) REFERENCES preprocess_contract(contract_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
-- Phase 2 §3.2/§9.6 쟁점-06, P1.
CREATE TABLE golden_set_version (
 golden_version_id CHAR(36) PRIMARY KEY, version_no INT NOT NULL UNIQUE,
 state ENUM('candidate','approved','retired') NOT NULL,
 creation_mode ENUM('manual_curation','bootstrap_from_hold_out_split') NOT NULL,
 derived_from_snapshot_id CHAR(36) NULL, source_manifest_hash CHAR(64) NULL,
 curation_policy_version VARCHAR(40) NOT NULL, class_map_hash CHAR(64) NOT NULL,
 preprocess_contract_hash CHAR(64) NOT NULL, item_count_by_class JSON NOT NULL,
 overlap_check_hash CHAR(64) NOT NULL,
 development_exposure_status ENUM('isolated','tested_only','exposed') NOT NULL,
 created_by CHAR(36) NOT NULL, approved_by CHAR(36) NULL, approval_event_id CHAR(36) NULL,
 created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), approved_at DATETIME(6) NULL,
 FOREIGN KEY(derived_from_snapshot_id) REFERENCES dataset_snapshot(snapshot_id),
 FOREIGN KEY(approval_event_id) REFERENCES approval_event(approval_event_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
-- Phase 2 §3.2/§9.6 쟁점-06, P1.
CREATE TABLE golden_set_item (
 golden_item_id CHAR(36) PRIMARY KEY, golden_version_id CHAR(36) NOT NULL, image_id CHAR(36) NOT NULL,
 assignment_id CHAR(36) NOT NULL, byte_hash CHAR(64) NOT NULL,
 label_verification_state ENUM('verified','pending') NOT NULL, label_verified_by CHAR(36) NULL,
 inclusion_reason TEXT NULL, UNIQUE KEY uk_gsi_hash(golden_version_id,byte_hash),
 FOREIGN KEY(golden_version_id) REFERENCES golden_set_version(golden_version_id),
 FOREIGN KEY(image_id) REFERENCES image_object(image_id), FOREIGN KEY(assignment_id) REFERENCES class_assignment(assignment_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
-- Phase 2 §3.2/§9.6 쟁점-06, P1.
CREATE TABLE golden_set_candidate (
 candidate_id CHAR(36) PRIMARY KEY, golden_version_id CHAR(36) NULL, class_version_id CHAR(36) NOT NULL,
 image_id CHAR(36) NOT NULL, assignment_id CHAR(36) NOT NULL,
 state ENUM('pending','selected','rejected') NOT NULL, added_by CHAR(36) NOT NULL, added_at DATETIME(6) NOT NULL,
 reviewed_by CHAR(36) NULL, reviewed_at DATETIME(6) NULL, rejection_reason TEXT NULL,
 KEY ix_gsc_version_state(golden_version_id,state), KEY ix_gsc_class_state(class_version_id,state),
 FOREIGN KEY(golden_version_id) REFERENCES golden_set_version(golden_version_id),
 FOREIGN KEY(class_version_id) REFERENCES food_class_version(version_id), FOREIGN KEY(image_id) REFERENCES image_object(image_id),
 FOREIGN KEY(assignment_id) REFERENCES class_assignment(assignment_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
-- Phase 2 §3.3/§9.1·§9.7 쟁점-01·07, P1/P2/P3/P4/P5/P8.
CREATE TABLE training_run (
 run_id CHAR(36) PRIMARY KEY, snapshot_id CHAR(36) NOT NULL, config_version_id CHAR(36) NOT NULL,
 config_version_bound_at DATETIME(6) NOT NULL, cycle_id CHAR(36) NULL, iteration_no INT NOT NULL DEFAULT 1,
 parent_run_id CHAR(36) NULL, phase_statuses JSON NOT NULL, checkpoint_refs JSON NOT NULL,
 model_artifact_hash CHAR(64) NULL, status ENUM('queued','running','succeeded','failed','evaluated') NOT NULL,
 started_at DATETIME(6) NULL, finished_at DATETIME(6) NULL, failure_code VARCHAR(80) NULL,
 phase_plan ENUM('full_pretrain_then_integrate','classifier_only_finetune') NOT NULL,
 trigger_reason ENUM('user_request','auto_pretrain_iteration','bleed_exclusion','class_merge') NOT NULL,
 source_run_id CHAR(36) NULL, source_artifact_hash CHAR(64) NULL, backbone_hash CHAR(64) NULL,
 exclusion_approval_event_id CHAR(36) NULL, target_class_version_ids JSON NOT NULL,
 source_merge_version_id CHAR(36) NULL, source_impact_report_id CHAR(36) NULL,
 FOREIGN KEY(snapshot_id) REFERENCES dataset_snapshot(snapshot_id), FOREIGN KEY(config_version_id) REFERENCES dynamic_config_version(version_id),
 FOREIGN KEY(cycle_id) REFERENCES auto_pretrain_cycle(cycle_id), FOREIGN KEY(parent_run_id) REFERENCES training_run(run_id),
 FOREIGN KEY(source_run_id) REFERENCES training_run(run_id), FOREIGN KEY(exclusion_approval_event_id) REFERENCES approval_event(approval_event_id),
 FOREIGN KEY(source_merge_version_id) REFERENCES food_class_version(version_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
-- Phase 2 §3.3/§4.1-§4.8, §9.1 쟁점-01, P1/P2/P3/P4/P8.
CREATE TABLE evaluation_run (
 evaluation_id CHAR(36) PRIMARY KEY, training_run_id CHAR(36) NOT NULL, release_id CHAR(36) NULL,
 evaluation_type ENUM('golden','device','preprocess_contract','bleed','tflite_consistency') NOT NULL,
 triggered_by VARCHAR(80) NOT NULL, status ENUM('queued','running','awaiting_device','succeeded','failed','timed_out') NOT NULL,
 config_version_id CHAR(36) NOT NULL, result_ref_hashes JSON NULL, started_at DATETIME(6) NULL,
 finished_at DATETIME(6) NULL, error_code VARCHAR(80) NULL,
 FOREIGN KEY(training_run_id) REFERENCES training_run(run_id), FOREIGN KEY(config_version_id) REFERENCES dynamic_config_version(version_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
-- Phase 2 §3.3, P3/P4/P7.
CREATE TABLE confusion_matrix_entry (
 entry_id CHAR(36) PRIMARY KEY, evaluation_id CHAR(36) NOT NULL,
 scope_type ENUM('snapshot','release','device','field') NOT NULL, scope_id CHAR(36) NOT NULL,
 true_class_version_id CHAR(36) NOT NULL, predicted_class_version_id CHAR(36) NOT NULL,
 `count` BIGINT NOT NULL, sample_ref_hash CHAR(64) NULL,
 KEY ix_cme_eval(evaluation_id), KEY ix_cme_scope(scope_type,scope_id),
 FOREIGN KEY(evaluation_id) REFERENCES evaluation_run(evaluation_id),
 FOREIGN KEY(true_class_version_id) REFERENCES food_class_version(version_id),
 FOREIGN KEY(predicted_class_version_id) REFERENCES food_class_version(version_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
-- Phase 2 §3.3/§4.3, P3/P4.
CREATE TABLE bleed_candidate (
 candidate_id CHAR(36) PRIMARY KEY, evaluation_id CHAR(36) NOT NULL, class_version_id CHAR(36) NOT NULL,
 formula_version VARCHAR(64) NOT NULL, score_f DECIMAL(8,6) NOT NULL, contributing_classes JSON NOT NULL,
 operator_decision ENUM('pending','keep','exclude','retest') NOT NULL,
 approval_event_id CHAR(36) NULL, FOREIGN KEY(evaluation_id) REFERENCES evaluation_run(evaluation_id),
 FOREIGN KEY(class_version_id) REFERENCES food_class_version(version_id), FOREIGN KEY(approval_event_id) REFERENCES approval_event(approval_event_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
-- Phase 2 §3.3, P1.
CREATE TABLE device_certification_matrix (
 certification_id CHAR(36) PRIMARY KEY, device_model VARCHAR(160) NOT NULL, os_name VARCHAR(40) NOT NULL,
 os_version_range VARCHAR(80) NOT NULL, runtime_version VARCHAR(80) NOT NULL,
 delegate ENUM('CPU','XNNPACK','GPU','NNAPI','CoreML','OTHER') NOT NULL,
 matrix_version INT NOT NULL, state ENUM('proposed','certified','deprecated') NOT NULL, combination_hash CHAR(64) NOT NULL,
 UNIQUE KEY uk_dcm_version_hash(matrix_version,combination_hash), KEY ix_dcm_model(device_model), KEY ix_dcm_os(os_name), KEY ix_dcm_delegate(delegate)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
-- Phase 2 §3.3/§9.1·§9.5·§9.7, P1/P2/P3/P4/P8.
CREATE TABLE model_release (
 release_id CHAR(36) PRIMARY KEY, training_run_id CHAR(36) NOT NULL, golden_version_id CHAR(36) NOT NULL,
 artifact_hash CHAR(64) NOT NULL UNIQUE,
 status ENUM('candidate','blocked','approved','active','deprecated','revoked') NOT NULL,
 created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), activated_at DATETIME(6) NULL,
 deprecated_at DATETIME(6) NULL, revoked_at DATETIME(6) NULL,
 FOREIGN KEY(training_run_id) REFERENCES training_run(run_id), FOREIGN KEY(golden_version_id) REFERENCES golden_set_version(golden_version_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
-- Phase 2 §3.3/§9.5 쟁점-05, P1/P2/P8.
CREATE TABLE release_meta (
 release_id CHAR(36) PRIMARY KEY, preprocess_contract_hash CHAR(64) NOT NULL, label_map_hash CHAR(64) NOT NULL,
 device_matrix_version INT NOT NULL, gate_flags JSON NOT NULL, exception_scope JSON NULL, policy_version BIGINT NOT NULL,
 FOREIGN KEY(release_id) REFERENCES model_release(release_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
-- Phase 2 §3.3/§9.1·§9.5, P2/P4/P8.
CREATE TABLE release_approval (
 release_approval_id CHAR(36) PRIMARY KEY, release_id CHAR(36) NOT NULL, approval_event_id CHAR(36) NOT NULL,
 decision ENUM('approve','reject','exception') NOT NULL, exception_scope JSON NULL,
 exclusion_strategy ENUM('classifier_finetune','full_retrain','none') NULL,
 exclusion_target_class_ids JSON NULL, created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
 FOREIGN KEY(release_id) REFERENCES model_release(release_id), FOREIGN KEY(approval_event_id) REFERENCES approval_event(approval_event_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
-- Phase 2 §3.4/§9.2 쟁점-02, P1/P6/P8.
CREATE TABLE field_feedback_tombstone (
 tombstone_id CHAR(36) PRIMARY KEY, original_object_key_hash CHAR(64) NOT NULL,
 deleted_at DATETIME(6) NOT NULL, deleted_by CHAR(36) NOT NULL, legal_basis_ref VARCHAR(512) NULL,
 consent_withdrawal_ref VARCHAR(512) NULL, backup_purged_at DATETIME(6) NULL, KEY ix_fft_deleted(deleted_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
-- Phase 2 §3.4/§9.2 쟁점-02, P1/P6/P8.
CREATE TABLE field_feedback_event (
 event_id CHAR(36) PRIMARY KEY, release_id CHAR(36) NOT NULL, installation_token_hash CHAR(64) NOT NULL,
 device_certification_id CHAR(36) NOT NULL, contract_hash CHAR(64) NOT NULL,
 golden_item_id CHAR(36) NULL, input_sha256 CHAR(64) NOT NULL, predicted_class_version_id CHAR(36) NOT NULL,
 score_vector JSON NOT NULL, self_label_version_id CHAR(36) NULL, object_key VARCHAR(512) NULL,
 verification_image_object_key VARCHAR(512) NULL,
 retention_state ENUM('held','deletion_pending','deleted','retained') NOT NULL,
 tombstone_ref CHAR(36) NULL, created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
 KEY ix_ffe_token(installation_token_hash), KEY ix_ffe_contract(contract_hash), KEY ix_ffe_input(input_sha256), KEY ix_ffe_retention(retention_state),
 FOREIGN KEY(release_id) REFERENCES model_release(release_id), FOREIGN KEY(device_certification_id) REFERENCES device_certification_matrix(certification_id),
 FOREIGN KEY(golden_item_id) REFERENCES golden_set_item(golden_item_id), FOREIGN KEY(predicted_class_version_id) REFERENCES food_class_version(version_id),
 FOREIGN KEY(self_label_version_id) REFERENCES food_class_version(version_id), FOREIGN KEY(tombstone_ref) REFERENCES field_feedback_tombstone(tombstone_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
-- Phase 2 §3.4/§9.2 쟁점-02, P1/P6/P8.
CREATE TABLE field_feedback_verification (
 verification_id CHAR(36) PRIMARY KEY, event_id CHAR(36) NOT NULL, verifier_id CHAR(36) NOT NULL,
 verified_class_version_id CHAR(36) NULL, decision ENUM('agree','disagree','unreadable','disputed') NOT NULL,
 blinded BOOL NOT NULL, created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6), KEY ix_ffv_verifier(verifier_id),
 FOREIGN KEY(event_id) REFERENCES field_feedback_event(event_id), FOREIGN KEY(verified_class_version_id) REFERENCES food_class_version(version_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
-- Phase 2 §3.4/§9.7 쟁점-07, P3/P4/P7/P8.
CREATE TABLE label_change_impact_report (
 report_id CHAR(36) PRIMARY KEY, change_type ENUM('bleed_exclusion','class_merge') NOT NULL,
 source_class_version_ids JSON NOT NULL, target_class_version_id CHAR(36) NULL, label_mapping JSON NULL,
 affected_image_count INT NOT NULL, affected_golden_item_count INT NOT NULL,
 recommended_training_plan ENUM('classifier_only_finetune','full_retrain','merge_specific') NOT NULL,
 resolved_state ENUM('open','analysis_complete','training_in_progress','release_approved','user_transition_complete') NOT NULL,
 assigned_to CHAR(36) NULL, last_state_changed_at DATETIME(6) NOT NULL,
 assignment_id CHAR(36) NULL, scope_hash CHAR(64) NOT NULL, affected_refs JSON NOT NULL,
 created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
 FOREIGN KEY(target_class_version_id) REFERENCES food_class_version(version_id), FOREIGN KEY(assignment_id) REFERENCES class_assignment(assignment_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
ALTER TABLE training_run ADD CONSTRAINT fk_training_impact_report
 FOREIGN KEY(source_impact_report_id) REFERENCES label_change_impact_report(report_id);
-- Phase 2 §3.4, P1/P2/P7/P8.
CREATE TABLE quarterly_report (
 report_id CHAR(36) PRIMARY KEY, period_start DATE NOT NULL, period_end DATE NOT NULL,
 scope_hash CHAR(64) NOT NULL, schema_version VARCHAR(40) NOT NULL, metric_payload JSON NOT NULL,
 missingness JSON NOT NULL, recipient_role VARCHAR(80) NOT NULL, approval_event_id CHAR(36) NULL,
 created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
 UNIQUE KEY uk_qr_period_scope(period_start,period_end,scope_hash),
 FOREIGN KEY(approval_event_id) REFERENCES approval_event(approval_event_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
-- Phase 2 §3.1/§3.4/§9 Cycle 1 deferred FKs, P6/P8.
ALTER TABLE isolation_bulk_manifest ADD CONSTRAINT fk_ibm_training_run FOREIGN KEY(triggered_by_training_run_id) REFERENCES training_run(run_id);
ALTER TABLE isolation_bulk_manifest ADD CONSTRAINT fk_ibm_cycle FOREIGN KEY(triggered_by_cycle_id) REFERENCES auto_pretrain_cycle(cycle_id);
ALTER TABLE field_feedback_access_audit ADD CONSTRAINT fk_ffaa_event FOREIGN KEY(event_id) REFERENCES field_feedback_event(event_id);
ALTER TABLE isolation_image ADD CONSTRAINT fk_ii_field_event FOREIGN KEY(source_event_id) REFERENCES field_feedback_event(event_id);

