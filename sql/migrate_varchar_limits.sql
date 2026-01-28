-- Migration script to fix varchar length issues
-- Run this to update existing database schema
-- Usage: psql -U postgres -d gmail_stats -f migrate_varchar_limits.sql

BEGIN;

-- Step 1: Drop views that depend on the columns we're altering
DROP VIEW IF EXISTS email_stats CASCADE;
DROP VIEW IF EXISTS largest_emails CASCADE;
DROP VIEW IF EXISTS unread_emails CASCADE;

-- Step 2: Increase varchar limits in emails table
ALTER TABLE emails
    ALTER COLUMN message_id TYPE VARCHAR(500),
    ALTER COLUMN thread_id TYPE VARCHAR(500),
    ALTER COLUMN sender_email TYPE VARCHAR(500),
    ALTER COLUMN sender_name TYPE TEXT,
    ALTER COLUMN recipient_email TYPE VARCHAR(500),
    ALTER COLUMN recipient_name TYPE TEXT;

-- Step 3: Increase varchar limits in attachments table
ALTER TABLE attachments
    ALTER COLUMN filename TYPE TEXT,
    ALTER COLUMN mime_type TYPE VARCHAR(200),
    ALTER COLUMN attachment_id TYPE VARCHAR(500);

-- Step 4: Increase varchar limits in email_recipients table
ALTER TABLE email_recipients
    ALTER COLUMN email_address TYPE VARCHAR(500),
    ALTER COLUMN display_name TYPE TEXT;

-- Step 5: Recreate views with updated column types
CREATE OR REPLACE VIEW email_stats AS
SELECT
    sender_email,
    COUNT(*) as email_count,
    SUM(size_bytes) as total_size_bytes,
    MIN(date_received) as first_email,
    MAX(date_received) as last_email,
    SUM(CASE WHEN is_read THEN 1 ELSE 0 END) as read_count,
    SUM(CASE WHEN is_starred THEN 1 ELSE 0 END) as starred_count,
    SUM(CASE WHEN has_attachments THEN 1 ELSE 0 END) as emails_with_attachments
FROM emails
GROUP BY sender_email
ORDER BY email_count DESC;

CREATE OR REPLACE VIEW largest_emails AS
SELECT
    id,
    message_id,
    subject,
    sender_email,
    date_received,
    size_bytes,
    ROUND(size_bytes / 1024.0 / 1024.0, 2) as size_mb
FROM emails
ORDER BY size_bytes DESC
LIMIT 100;

CREATE OR REPLACE VIEW unread_emails AS
SELECT
    id,
    message_id,
    subject,
    sender_email,
    date_received,
    snippet
FROM emails
WHERE is_read = FALSE
ORDER BY date_received DESC;

COMMIT;

-- Verify changes
\d emails
\d attachments
\d email_recipients

SELECT 'Migration completed successfully!' as status;
