-- V004: Phase 3 Cycle 4 additions (Golden isolation proof and impact lineage).
ALTER TABLE dataset_snapshot
  ADD COLUMN development_exposure_status ENUM('isolated', 'tested_only', 'exposed') NOT NULL DEFAULT 'exposed' AFTER class_map_hash;

ALTER TABLE training_run
  ADD CONSTRAINT fk_tr_impact_report FOREIGN KEY (source_impact_report_id) REFERENCES label_change_impact_report(report_id);
