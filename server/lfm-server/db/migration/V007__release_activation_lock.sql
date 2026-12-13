CREATE TABLE release_activation_lock (
    lock_id TINYINT PRIMARY KEY,
    CHECK (lock_id = 1)
) ENGINE=InnoDB;

INSERT INTO release_activation_lock (lock_id) VALUES (1);
