-- SkillCV MySQL schema. Generated from app/models.py (python -m app.init_db creates the same tables).
-- CREATE DATABASE skillcv CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE users (
	id VARCHAR(36) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	email VARCHAR(254) NOT NULL, 
	password_hash VARCHAR(100) NOT NULL, 
	location VARCHAR(120) NOT NULL, 
	target_role VARCHAR(120) NOT NULL, 
	email_notifications BOOL NOT NULL, 
	ai_suggestions BOOL NOT NULL, 
	weekly_report BOOL NOT NULL, 
	created_at DATETIME(6) NOT NULL, 
	PRIMARY KEY (id)
);

CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE TABLE documents (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	name VARCHAR(200) NOT NULL, 
	organization VARCHAR(200) NOT NULL, 
	category VARCHAR(40) NOT NULL, 
	issue_date DATE NOT NULL, 
	expiry_date DATE, 
	credential_id VARCHAR(200) NOT NULL, 
	verification_url VARCHAR(2048) NOT NULL, 
	description TEXT NOT NULL, 
	academic_type VARCHAR(60) NOT NULL, 
	academic_year VARCHAR(30) NOT NULL, 
	semester VARCHAR(2) NOT NULL, 
	in_resume BOOL NOT NULL, 
	original_filename VARCHAR(255) NOT NULL, 
	stored_name VARCHAR(80) NOT NULL, 
	mime_type VARCHAR(60) NOT NULL, 
	size_bytes BIGINT NOT NULL, 
	created_at DATETIME(6) NOT NULL, 
	updated_at DATETIME(6) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_documents_user_created ON documents (user_id, created_at);

CREATE TABLE resume_uploads (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	original_filename VARCHAR(255) NOT NULL, 
	stored_name VARCHAR(80) NOT NULL, 
	mime_type VARCHAR(100) NOT NULL, 
	size_bytes BIGINT NOT NULL, 
	created_at DATETIME(6) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_resume_uploads_user_created ON resume_uploads (user_id, created_at);

CREATE TABLE resumes (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	full_name VARCHAR(120) NOT NULL, 
	job_title VARCHAR(120) NOT NULL, 
	email VARCHAR(254) NOT NULL, 
	summary TEXT NOT NULL, 
	experience TEXT NOT NULL, 
	skills TEXT NOT NULL, 
	created_at DATETIME(6) NOT NULL, 
	updated_at DATETIME(6) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_resumes_user_updated ON resumes (user_id, updated_at);
