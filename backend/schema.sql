-- SkillCV schema for a FRESH install (MySQL 8 / MariaDB 10.4+).
-- Existing databases: do NOT run this. Use migrations/001_upgrade_from_v1.sql or `python -m app.migrate`.
-- Create the database first, e.g.:  CREATE DATABASE skillcv CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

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
	mime_type VARCHAR(100) NOT NULL, 
	size_bytes BIGINT NOT NULL, 
	created_at DATETIME(6) NOT NULL, 
	updated_at DATETIME(6) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_documents_user_created ON documents (user_id, created_at);

CREATE TABLE learning_progress (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	skill VARCHAR(120) NOT NULL, 
	`role` VARCHAR(160) NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	done_items JSON, 
	notes TEXT NOT NULL, 
	created_at DATETIME(6) NOT NULL, 
	updated_at DATETIME(6) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_learning_user_skill_role UNIQUE (user_id, skill, `role`), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_learning_progress_user_id ON learning_progress (user_id);

CREATE TABLE resume_uploads (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	original_filename VARCHAR(255) NOT NULL, 
	stored_name VARCHAR(80) NOT NULL, 
	mime_type VARCHAR(100) NOT NULL, 
	size_bytes BIGINT NOT NULL, 
	extracted_text LONGTEXT NOT NULL, 
	parsed JSON, 
	parse_notes JSON, 
	created_at DATETIME(6) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_resume_uploads_user_created ON resume_uploads (user_id, created_at);

CREATE TABLE resumes (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	label VARCHAR(160) NOT NULL, 
	target_role VARCHAR(120) NOT NULL, 
	template VARCHAR(30) NOT NULL, 
	content JSON, 
	source_upload_id VARCHAR(36), 
	full_name VARCHAR(120) NOT NULL, 
	job_title VARCHAR(120) NOT NULL, 
	email VARCHAR(254) NOT NULL, 
	summary TEXT NOT NULL, 
	experience TEXT NOT NULL, 
	skills TEXT NOT NULL, 
	created_at DATETIME(6) NOT NULL, 
	updated_at DATETIME(6) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(source_upload_id) REFERENCES resume_uploads (id) ON DELETE SET NULL
);

CREATE INDEX ix_resumes_user_updated ON resumes (user_id, updated_at);

CREATE TABLE job_descriptions (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	title VARCHAR(160) NOT NULL, 
	company VARCHAR(160) NOT NULL, 
	url VARCHAR(2048) NOT NULL, 
	description TEXT NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	resume_id VARCHAR(36), 
	created_at DATETIME(6) NOT NULL, 
	updated_at DATETIME(6) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(resume_id) REFERENCES resumes (id) ON DELETE SET NULL
);

CREATE INDEX ix_job_descriptions_user_updated ON job_descriptions (user_id, updated_at);

CREATE TABLE resume_versions (
	id VARCHAR(36) NOT NULL, 
	resume_id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	version_no INTEGER NOT NULL, 
	label VARCHAR(160) NOT NULL, 
	snapshot JSON NOT NULL, 
	created_at DATETIME(6) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(resume_id) REFERENCES resumes (id) ON DELETE CASCADE, 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_resume_versions_resume ON resume_versions (resume_id, version_no);

CREATE TABLE skill_gap_reports (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	resume_id VARCHAR(36), 
	`role` VARCHAR(160) NOT NULL, 
	experience_level VARCHAR(20) NOT NULL, 
	mode VARCHAR(20) NOT NULL, 
	match_percent INTEGER NOT NULL, 
	input_skills JSON NOT NULL, 
	result JSON NOT NULL, 
	created_at DATETIME(6) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(resume_id) REFERENCES resumes (id) ON DELETE SET NULL
);

CREATE INDEX ix_skill_gap_reports_user_created ON skill_gap_reports (user_id, created_at);

CREATE TABLE ats_reports (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	resume_id VARCHAR(36), 
	upload_id VARCHAR(36), 
	job_description_id VARCHAR(36), 
	resume_label VARCHAR(200) NOT NULL, 
	job_title VARCHAR(160) NOT NULL, 
	job_description TEXT NOT NULL, 
	score INTEGER NOT NULL, 
	result JSON NOT NULL, 
	created_at DATETIME(6) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(resume_id) REFERENCES resumes (id) ON DELETE SET NULL, 
	FOREIGN KEY(upload_id) REFERENCES resume_uploads (id) ON DELETE SET NULL, 
	FOREIGN KEY(job_description_id) REFERENCES job_descriptions (id) ON DELETE SET NULL
);

CREATE INDEX ix_ats_reports_user_created ON ats_reports (user_id, created_at);

CREATE TABLE custom_templates (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	name VARCHAR(60) NOT NULL, 
	description VARCHAR(200) NOT NULL, 
	style JSON NOT NULL, 
	created_at DATETIME(6) NOT NULL, 
	updated_at DATETIME(6) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_custom_templates_user ON custom_templates (user_id, created_at);
