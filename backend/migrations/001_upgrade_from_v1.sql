-- SkillCV upgrade v1 -> v2 (additive only: new tables + new nullable columns).
-- It NEVER drops, renames or rewrites existing tables, and never deletes rows.
--
-- 1) BACK UP FIRST:   mysqldump -u USER -p DBNAME > skillcv_backup_$(date +%F).sql
-- 2) Run ONCE against your existing database:   mysql -u USER -p DBNAME < migrations/001_upgrade_from_v1.sql
--    (Running it twice fails with "duplicate column"; that is harmless but pointless.
--     The Python migrator `python -m app.migrate` is idempotent and does the same job; prefer it.)
-- 3) Restore if anything looks wrong:   mysql -u USER -p DBNAME < skillcv_backup_YYYY-MM-DD.sql
CREATE TABLE learning_progress (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	skill VARCHAR(120) NOT NULL, 
	role VARCHAR(160) NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	done_items JSON, 
	notes TEXT NOT NULL, 
	created_at DATETIME(6) NOT NULL, 
	updated_at DATETIME(6) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_learning_user_skill_role UNIQUE (user_id, skill, role), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_learning_progress_user_id ON learning_progress (user_id);

ALTER TABLE resume_uploads ADD COLUMN extracted_text LONGTEXT NULL;

ALTER TABLE resume_uploads ADD COLUMN parsed JSON NULL;

ALTER TABLE resume_uploads ADD COLUMN parse_notes JSON NULL;

ALTER TABLE resumes ADD COLUMN label VARCHAR(160) NULL DEFAULT '';

ALTER TABLE resumes ADD COLUMN target_role VARCHAR(120) NULL DEFAULT '';

ALTER TABLE resumes ADD COLUMN template VARCHAR(30) NULL DEFAULT 'classic';

ALTER TABLE resumes ADD COLUMN content JSON NULL;

ALTER TABLE resumes ADD COLUMN source_upload_id VARCHAR(36) NULL;

ALTER TABLE resumes ADD CONSTRAINT fk_resumes_source_upload_id FOREIGN KEY (source_upload_id) REFERENCES resume_uploads (id) ON DELETE SET NULL;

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
	role VARCHAR(160) NOT NULL, 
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

