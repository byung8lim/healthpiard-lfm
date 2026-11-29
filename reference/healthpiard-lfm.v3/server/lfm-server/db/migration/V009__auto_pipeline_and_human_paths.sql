-- SOURCE V009__auto_pipeline_and_human_paths.sql
-- Healthpiard LFM v3.0/v3.1 Additive Migration: Human-Readable Storage Hierarchy & Policy-Driven Auto-Pipeline

CREATE TABLE IF NOT EXISTS pipeline_policy (
    id TINYINT UNSIGNED NOT NULL PRIMARY KEY DEFAULT 1,
    auto_pipeline_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    min_resolution_px SMALLINT UNSIGNED NOT NULL DEFAULT 160,
    min_blur_score DECIMAL(6,2) NOT NULL DEFAULT 45.00,
    min_luma TINYINT UNSIGNED NOT NULL DEFAULT 20,
    max_luma TINYINT UNSIGNED NOT NULL DEFAULT 240,
    max_phash_hamming TINYINT UNSIGNED NOT NULL DEFAULT 4,
    min_images_per_class INT UNSIGNED NOT NULL DEFAULT 50,
    min_initial_classes INT UNSIGNED NOT NULL DEFAULT 100,
    class_delta_trigger INT UNSIGNED NOT NULL DEFAULT 5,
    image_delta_trigger INT UNSIGNED NOT NULL DEFAULT 300,
    min_release_top1 DECIMAL(5,4) NOT NULL DEFAULT 0.8500,
    min_release_top3 DECIMAL(5,4) NOT NULL DEFAULT 0.9500,
    min_class_accuracy DECIMAL(5,4) NOT NULL DEFAULT 0.7500,
    prune_min_loss DECIMAL(6,3) NOT NULL DEFAULT 2.200,
    prune_max_confidence DECIMAL(5,4) NOT NULL DEFAULT 0.1500,
    max_prune_ratio DECIMAL(4,3) NOT NULL DEFAULT 0.150,
    max_auto_prune_rounds TINYINT UNSIGNED NOT NULL DEFAULT 2,
    auto_activate_release BOOLEAN NOT NULL DEFAULT TRUE,
    quarantine_retention_days SMALLINT UNSIGNED NOT NULL DEFAULT 3,
    updated_by VARCHAR(128) NOT NULL DEFAULT 'system',
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    CONSTRAINT ck_policy_singleton CHECK (id = 1)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

INSERT IGNORE INTO pipeline_policy (id) VALUES (1);

ALTER TABLE food_class
    ADD COLUMN last_seq INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '클래스별 파일 일련번호 채번 카운터',
    ADD COLUMN pass_count INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '현재 디스크에 존재하는 유효 PASS 이미지 수',
    ADD COLUMN last_accuracy DECIMAL(5,4) NULL COMMENT '최근 학습 Holdout 검증 정확도';

ALTER TABLE image_object
    ADD COLUMN seq_no INT UNSIGNED NULL COMMENT '클래스 내 고유 일련번호 (1..N)',
    ADD COLUMN shard_bucket CHAR(3) NULL COMMENT '2-Depth 균등 분산 버킷 (b00, b01...)',
    ADD COLUMN phash BIGINT UNSIGNED NULL COMMENT '64-bit Perceptual Hash (유사 중복 검출)',
    ADD COLUMN blur_score DECIMAL(8,2) NULL COMMENT 'Laplacian 선명도 점수',
    ADD COLUMN file_exists BOOLEAN NOT NULL DEFAULT TRUE COMMENT '물리 파일 디스크 존재 여부',
    ADD INDEX ix_image_phash (phash),
    ADD INDEX ix_image_file_exists (file_exists);

ALTER TABLE image_quality
    ADD COLUMN last_job_id BIGINT UNSIGNED NULL,
    ADD COLUMN last_loss DECIMAL(8,5) NULL COMMENT '최근 모델 평가 Cross-Entropy Loss',
    ADD COLUMN last_confidence DECIMAL(5,4) NULL COMMENT '정답 클래스에 대한 모델 예측 확률',
    ADD COLUMN pred_class_id BIGINT UNSIGNED NULL COMMENT '모델이 예측한 클래스 ID',
    ADD COLUMN is_noisy_suspect BOOLEAN NOT NULL DEFAULT FALSE COMMENT '정확도 저하 의심 불량 이미지 플래그',
    ADD INDEX ix_quality_noisy (status, is_noisy_suspect, last_loss);

ALTER TABLE training_job
    ADD COLUMN prune_round TINYINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '불량 이미지 자동제거 재학습 라운드',
    ADD COLUMN parent_job_id BIGINT UNSIGNED NULL COMMENT '자가 치유 이전 원본 Job ID';
