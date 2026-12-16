-- SkillCV: allow Word documents in My Documents.
-- A .docx MIME type is 71 characters; documents.mime_type was VARCHAR(60), which makes MySQL reject the row.
-- Widening a VARCHAR is lossless: existing rows are untouched.
--
-- 1) BACK UP FIRST:   mysqldump -u USER -p DBNAME > skillcv_backup_$(date +%F).sql
-- 2) Run ONCE:        mysql -u USER -p DBNAME < migrations/002_widen_document_mime.sql
--    (or simply:      python -m app.migrate        <- idempotent, does the same thing)
ALTER TABLE documents MODIFY COLUMN mime_type VARCHAR(100) NOT NULL;
