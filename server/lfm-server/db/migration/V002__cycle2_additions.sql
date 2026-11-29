-- Phase 2 §3.1/§3.3/§3.4 Cycle 2 additions; MySQL 8.4, P6/P8.
ALTER TABLE isolation_access_control
  ADD COLUMN scope_hash_version INT NOT NULL DEFAULT 1 AFTER scope_hash,
  ADD COLUMN scope_item_count INT NOT NULL DEFAULT 0 AFTER scope_hash_version,
  ADD COLUMN content_manifest_hash CHAR(64) NOT NULL DEFAULT '' AFTER scope_item_count;

CREATE TABLE isolation_bulk_manifest (
  manifest_id CHAR(36) PRIMARY KEY,
  created_by CHAR(36) NOT NULL,
  triggered_by_training_run_id CHAR(36) NULL,
  triggered_by_cycle_id CHAR(36) NULL,
  scope_hash CHAR(64) NOT NULL,
  scope_hash_version INT NOT NULL,
  item_count INT NOT NULL,
  item_list_object_key VARCHAR(512) NOT NULL,
  state ENUM('pending_approval','approved','expired') NOT NULL,
  created_at DATETIME NOT NULL,
  expires_at DATETIME NOT NULL,
  INDEX ix_isolation_manifest_state_expiry (state, expires_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE isolation_rule (
  rule_id CHAR(36) PRIMARY KEY,
  name VARCHAR(200) NOT NULL,
  description TEXT NULL,
  query_spec JSON NOT NULL,
  max_items_per_execution INT NOT NULL,
  active_from DATETIME NOT NULL,
  active_to DATETIME NULL,
  approval_mode ENUM('auto','operator_required') NOT NULL,
  created_by CHAR(36) NOT NULL,
  created_at DATETIME NOT NULL,
  approval_event_id CHAR(36) NULL,
  CONSTRAINT fk_isolation_rule_approval FOREIGN KEY (approval_event_id) REFERENCES approval_event(approval_event_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE isolation_rule_execution (
  execution_id CHAR(36) PRIMARY KEY,
  rule_id CHAR(36) NOT NULL,
  executed_at DATETIME NOT NULL,
  resolved_manifest_id CHAR(36) NULL,
  result_count INT NOT NULL,
  status ENUM('resolved','awaiting_approval','approved','rejected') NOT NULL,
  CONSTRAINT fk_rule_execution_rule FOREIGN KEY (rule_id) REFERENCES isolation_rule(rule_id),
  CONSTRAINT fk_rule_execution_manifest FOREIGN KEY (resolved_manifest_id) REFERENCES isolation_bulk_manifest(manifest_id),
  INDEX ix_rule_execution_time (rule_id, executed_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE field_feedback_access_audit (
  audit_id CHAR(36) PRIMARY KEY,
  event_id CHAR(36) NULL,
  actor_id CHAR(36) NULL,
  action ENUM('for_verification','full_view','blind_verification_submit') NOT NULL,
  access_outcome ENUM('granted','denied','error') NOT NULL,
  denial_reason ENUM('unauthenticated','forbidden_role','verification_incomplete','event_not_found','policy_blocked') NULL,
  effective_view ENUM('blinded','full','none') NULL,
  occurred_at DATETIME NOT NULL,
  request_id VARCHAR(64) NULL,
  user_agent_hash CHAR(64) NULL,
  created_at DATETIME NOT NULL,
  INDEX ix_feedback_audit_event_time (event_id, occurred_at),
  INDEX ix_feedback_audit_actor_time (actor_id, occurred_at),
  INDEX ix_feedback_audit_action_time (action, occurred_at),
  INDEX ix_feedback_audit_time (occurred_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE auto_pretrain_cycle (
  cycle_id CHAR(36) PRIMARY KEY,
  target_classes JSON NOT NULL,
  quality_target DECIMAL(5,4) NOT NULL,
  max_iterations INT NOT NULL,
  started_at DATETIME NOT NULL,
  finished_at DATETIME NULL,
  state ENUM('active','paused','completed','failed','cancelled') NOT NULL DEFAULT 'active',
  state_version INT NOT NULL DEFAULT 0,
  state_changed_at DATETIME NOT NULL,
  state_changed_by CHAR(36) NULL,
  active_phase ENUM('running_training','waiting_data','waiting_approval') NULL,
  pause_reason ENUM('operator','timeout_data','timeout_approval') NULL,
  completion_reason ENUM('quality_reached','max_iterations') NULL,
  failure_reason ENUM('training_error','data_source_unavailable','system_error') NULL,
  cancellation_reason ENUM('operator_aborted') NULL,
  waiting_since DATETIME NULL,
  waiting_for_approval_event_id CHAR(36) NULL,
  last_progress_at DATETIME NOT NULL,
  CONSTRAINT fk_cycle_waiting_approval FOREIGN KEY (waiting_for_approval_event_id) REFERENCES approval_event(approval_event_id),
  CONSTRAINT valid_state_combo CHECK (
    (state='active' AND active_phase IS NOT NULL AND pause_reason IS NULL AND completion_reason IS NULL AND failure_reason IS NULL AND cancellation_reason IS NULL)
    OR (state='paused' AND active_phase IS NULL AND pause_reason IS NOT NULL AND completion_reason IS NULL AND failure_reason IS NULL AND cancellation_reason IS NULL)
    OR (state='completed' AND active_phase IS NULL AND pause_reason IS NULL AND completion_reason IS NOT NULL AND failure_reason IS NULL AND cancellation_reason IS NULL)
    OR (state='failed' AND active_phase IS NULL AND pause_reason IS NULL AND completion_reason IS NULL AND failure_reason IS NOT NULL AND cancellation_reason IS NULL)
    OR (state='cancelled' AND active_phase IS NULL AND pause_reason IS NULL AND completion_reason IS NULL AND failure_reason IS NULL AND cancellation_reason IS NOT NULL)
  )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

ALTER TABLE pipeline_run_ledger
  ADD COLUMN event_type VARCHAR(80) NOT NULL DEFAULT '' AFTER to_state,
  ADD COLUMN trigger_reason VARCHAR(80) NOT NULL DEFAULT '' AFTER event_type;
-- entity_type is already VARCHAR(60); auto_pretrain_cycle needs no ENUM migration.
