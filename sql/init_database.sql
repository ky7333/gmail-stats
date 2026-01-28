-- Create the database (run this as postgres superuser)
-- CREATE DATABASE gmail_stats;

-- Connect to the database before running the rest
-- \c gmail_stats;

-- Create emails table
CREATE TABLE IF NOT EXISTS emails (
    id SERIAL PRIMARY KEY,
    message_id VARCHAR(500) UNIQUE NOT NULL,
    thread_id VARCHAR(500),
    subject TEXT,
    sender_email VARCHAR(500),
    sender_name TEXT,
    recipient_email VARCHAR(500),
    recipient_name TEXT,
    date_received TIMESTAMP,
    date_sent TIMESTAMP,
    body_plain TEXT,
    body_html TEXT,
    snippet TEXT,
    labels TEXT[],
    size_bytes INTEGER,
    is_read BOOLEAN DEFAULT FALSE,
    is_starred BOOLEAN DEFAULT FALSE,
    is_important BOOLEAN DEFAULT FALSE,
    has_attachments BOOLEAN DEFAULT FALSE,
    is_deleted BOOLEAN DEFAULT FALSE,
    deleted_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create attachments table
CREATE TABLE IF NOT EXISTS attachments (
    id SERIAL PRIMARY KEY,
    email_id INTEGER REFERENCES emails(id) ON DELETE CASCADE,
    filename TEXT,
    mime_type VARCHAR(200),
    size_bytes INTEGER,
    attachment_id VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create recipients table (for handling multiple recipients)
CREATE TABLE IF NOT EXISTS email_recipients (
    id SERIAL PRIMARY KEY,
    email_id INTEGER REFERENCES emails(id) ON DELETE CASCADE,
    recipient_type VARCHAR(10), -- 'to', 'cc', 'bcc'
    email_address VARCHAR(500),
    display_name TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_emails_message_id ON emails(message_id);
CREATE INDEX IF NOT EXISTS idx_emails_thread_id ON emails(thread_id);
CREATE INDEX IF NOT EXISTS idx_emails_sender_email ON emails(sender_email);
CREATE INDEX IF NOT EXISTS idx_emails_date_received ON emails(date_received);
CREATE INDEX IF NOT EXISTS idx_emails_labels ON emails USING GIN(labels);
CREATE INDEX IF NOT EXISTS idx_email_recipients_email_id ON email_recipients(email_id);
CREATE INDEX IF NOT EXISTS idx_email_recipients_email_address ON email_recipients(email_address);
CREATE INDEX IF NOT EXISTS idx_attachments_email_id ON attachments(email_id);

-- Create function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create trigger to automatically update updated_at
CREATE TRIGGER update_emails_updated_at
    BEFORE UPDATE ON emails
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Create views for analytics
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

COMMENT ON TABLE emails IS 'Stores email messages from Gmail';
COMMENT ON TABLE attachments IS 'Stores email attachment metadata';
COMMENT ON TABLE email_recipients IS 'Stores all recipients (to, cc, bcc) for each email';
COMMENT ON VIEW email_stats IS 'Statistics about emails grouped by sender';
COMMENT ON VIEW largest_emails IS 'Top 100 largest emails by size';
COMMENT ON VIEW unread_emails IS 'All unread emails';
