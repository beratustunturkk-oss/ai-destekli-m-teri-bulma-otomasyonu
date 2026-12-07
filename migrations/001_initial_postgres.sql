-- Initial schema reference v1. Empty databases only. Back up before schema changes.



CREATE TABLE organizations (
	id VARCHAR(36) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	settings JSON NOT NULL, 
	PRIMARY KEY (id)
)

;


CREATE TABLE api_usage (
	id VARCHAR(36) NOT NULL, 
	org_id VARCHAR(36) NOT NULL, 
	provider VARCHAR(30) NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	tokens INTEGER NOT NULL, 
	created TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(org_id) REFERENCES organizations (id)
)

;

CREATE INDEX ix_api_usage_org_id ON api_usage (org_id);

CREATE INDEX ix_api_usage_provider ON api_usage (provider);


CREATE TABLE automations (
	id VARCHAR(36) NOT NULL, 
	org_id VARCHAR(36) NOT NULL, 
	name VARCHAR(150) NOT NULL, 
	enabled BOOLEAN NOT NULL, 
	interval_hours INTEGER NOT NULL, 
	next_run TIMESTAMP WITH TIME ZONE NOT NULL, 
	config JSON NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(org_id) REFERENCES organizations (id)
)

;

CREATE INDEX ix_automations_org_id ON automations (org_id);


CREATE TABLE businesses (
	id VARCHAR(36) NOT NULL, 
	org_id VARCHAR(36) NOT NULL, 
	identity VARCHAR(300) NOT NULL, 
	name VARCHAR(200) NOT NULL, 
	category VARCHAR(100) NOT NULL, 
	stage VARCHAR(50) NOT NULL, 
	score INTEGER, 
	suppressed BOOLEAN NOT NULL, 
	data JSON NOT NULL, 
	created TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (org_id, identity), 
	FOREIGN KEY(org_id) REFERENCES organizations (id)
)

;

CREATE INDEX ix_businesses_org_id ON businesses (org_id);

CREATE INDEX ix_businesses_stage ON businesses (stage);


CREATE TABLE tasks (
	id VARCHAR(36) NOT NULL, 
	org_id VARCHAR(36) NOT NULL, 
	kind VARCHAR(40) NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	progress INTEGER NOT NULL, 
	params JSON NOT NULL, 
	result JSON NOT NULL, 
	cancelled BOOLEAN NOT NULL, 
	attempts INTEGER NOT NULL, 
	created TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(org_id) REFERENCES organizations (id)
)

;

CREATE INDEX ix_tasks_org_id ON tasks (org_id);


CREATE TABLE users (
	id VARCHAR(36) NOT NULL, 
	org_id VARCHAR(36) NOT NULL, 
	email VARCHAR(254) NOT NULL, 
	password VARCHAR(300) NOT NULL, 
	role VARCHAR(20) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(org_id) REFERENCES organizations (id), 
	UNIQUE (email)
)

;

CREATE INDEX ix_users_org_id ON users (org_id);


CREATE TABLE records (
	id VARCHAR(36) NOT NULL, 
	org_id VARCHAR(36) NOT NULL, 
	business_id VARCHAR(36), 
	kind VARCHAR(40) NOT NULL, 
	data JSON NOT NULL, 
	created TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(org_id) REFERENCES organizations (id), 
	FOREIGN KEY(business_id) REFERENCES businesses (id) ON DELETE CASCADE
)

;

CREATE INDEX ix_records_business_id ON records (business_id);

CREATE INDEX ix_records_kind ON records (kind);

CREATE INDEX ix_records_org_id ON records (org_id);


CREATE TABLE sessions (
	id VARCHAR(64) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	expires TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
)

;