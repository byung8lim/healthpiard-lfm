CREATE DATABASE IF NOT EXISTS lfm CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE lfm;
SOURCE /migrations/V001__core_v4_schema.sql;
SOURCE /migrations/V002__cycle2_additions.sql;
SOURCE /migrations/V003__cycle2_domain.sql;
SOURCE /migrations/V004__cycle4_additions.sql;
SOURCE /migrations/V005__operators_and_sessions.sql;
SOURCE /migrations/V006__training_worker.sql;
