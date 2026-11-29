-- V005: operator entities, roles, assignments, and bearer sessions.
CREATE TABLE operator (
  operator_id CHAR(36) PRIMARY KEY,
  external_id VARCHAR(160) NOT NULL UNIQUE,
  display_name VARCHAR(160) NOT NULL,
  email VARCHAR(255),
  state ENUM('active','suspended','retired') NOT NULL DEFAULT 'active',
  created_at DATETIME NOT NULL,
  updated_at DATETIME NOT NULL
) ENGINE=InnoDB;

CREATE TABLE operator_role (
  role_id CHAR(36) PRIMARY KEY,
  role_name VARCHAR(80) NOT NULL UNIQUE,
  permissions JSON NOT NULL,
  description TEXT,
  created_at DATETIME NOT NULL,
  created_by CHAR(36)
) ENGINE=InnoDB;

CREATE TABLE operator_role_assignment (
  assignment_id CHAR(36) PRIMARY KEY,
  operator_id CHAR(36) NOT NULL,
  role_id CHAR(36) NOT NULL,
  scope JSON,
  granted_by CHAR(36) NOT NULL,
  granted_at DATETIME NOT NULL,
  expires_at DATETIME,
  revoked_at DATETIME,
  FOREIGN KEY (operator_id) REFERENCES operator(operator_id),
  FOREIGN KEY (role_id) REFERENCES operator_role(role_id),
  INDEX (operator_id, revoked_at),
  INDEX (role_id, revoked_at)
) ENGINE=InnoDB;

CREATE TABLE user_session (
  session_id CHAR(36) PRIMARY KEY,
  operator_id CHAR(36) NOT NULL,
  token_hash CHAR(64) NOT NULL UNIQUE,
  issued_at DATETIME NOT NULL,
  expires_at DATETIME NOT NULL,
  revoked_at DATETIME,
  last_seen_at DATETIME,
  user_agent_hash CHAR(64),
  FOREIGN KEY (operator_id) REFERENCES operator(operator_id),
  INDEX (operator_id, revoked_at),
  INDEX (expires_at)
) ENGINE=InnoDB;
