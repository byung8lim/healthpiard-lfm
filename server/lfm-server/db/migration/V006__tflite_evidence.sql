CREATE TABLE tflite_evaluation_result (
 evaluation_id CHAR(36) PRIMARY KEY,
 golden_version_id CHAR(36) NOT NULL,
 golden_evaluation_id CHAR(36) NOT NULL,
 artifact_hash CHAR(64) NOT NULL,
 per_class JSON NOT NULL,
 KEY ix_tflite_evidence(golden_version_id, artifact_hash),
 FOREIGN KEY(evaluation_id) REFERENCES evaluation_run(evaluation_id),
 FOREIGN KEY(golden_version_id) REFERENCES golden_set_version(golden_version_id),
 FOREIGN KEY(golden_evaluation_id) REFERENCES evaluation_run(evaluation_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
