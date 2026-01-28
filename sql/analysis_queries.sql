-- Useful queries for Gmail cleanup analysis

-- ============================================
-- STORAGE ANALYSIS
-- ============================================

-- Total storage used
SELECT
    ROUND(SUM(size_bytes)::numeric / 1024 / 1024 / 1024, 2) as total_gb,
    COUNT(*) as total_emails
FROM emails;

-- Storage by sender
SELECT
    sender_email,
    COUNT(*) as email_count,
    ROUND(SUM(size_bytes)::numeric / 1024 / 1024, 2) as total_mb,
    ROUND(AVG(size_bytes)::numeric / 1024, 2) as avg_kb,
    MAX(date_received) as last_email
FROM emails
GROUP BY sender_email
ORDER BY SUM(size_bytes) DESC
LIMIT 50;

-- Top 100 largest individual emails
SELECT
    id,
    subject,
    sender_email,
    date_received,
    ROUND(size_bytes::numeric / 1024 / 1024, 2) as size_mb,
    has_attachments,
    is_read
FROM emails
ORDER BY size_bytes DESC
LIMIT 100;

-- ============================================
-- CLEANUP CANDIDATES
-- ============================================

-- Old unread emails (over 1 year old)
SELECT
    COUNT(*) as count,
    ROUND(SUM(size_bytes)::numeric / 1024 / 1024, 2) as total_mb
FROM emails
WHERE is_read = FALSE
  AND date_received < NOW() - INTERVAL '1 year';

-- Emails from automated senders (newsletters, notifications)
SELECT
    sender_email,
    COUNT(*) as count,
    ROUND(SUM(size_bytes)::numeric / 1024 / 1024, 2) as total_mb,
    MIN(date_received) as first_email,
    MAX(date_received) as last_email
FROM emails
WHERE sender_email LIKE '%noreply%'
   OR sender_email LIKE '%no-reply%'
   OR sender_email LIKE '%notification%'
   OR sender_email LIKE '%newsletter%'
GROUP BY sender_email
ORDER BY COUNT(*) DESC;

-- Large emails with attachments older than 6 months
SELECT
    subject,
    sender_email,
    date_received,
    ROUND(size_bytes::numeric / 1024 / 1024, 2) as size_mb
FROM emails
WHERE has_attachments = TRUE
  AND size_bytes > 5 * 1024 * 1024
  AND date_received < NOW() - INTERVAL '6 months'
ORDER BY size_bytes DESC;

-- ============================================
-- SENDER ANALYSIS
-- ============================================

-- Most frequent senders
SELECT
    sender_email,
    COUNT(*) as email_count,
    MIN(date_received) as first_email,
    MAX(date_received) as last_email,
    COUNT(*) FILTER (WHERE is_read = FALSE) as unread_count
FROM emails
GROUP BY sender_email
ORDER BY email_count DESC
LIMIT 100;

-- Senders with most unread emails
SELECT
    sender_email,
    COUNT(*) as unread_count,
    ROUND(SUM(size_bytes)::numeric / 1024 / 1024, 2) as total_mb
FROM emails
WHERE is_read = FALSE
GROUP BY sender_email
ORDER BY unread_count DESC
LIMIT 50;

-- ============================================
-- TIME-BASED ANALYSIS
-- ============================================

-- Emails by year
SELECT
    EXTRACT(YEAR FROM date_received) as year,
    COUNT(*) as email_count,
    ROUND(SUM(size_bytes)::numeric / 1024 / 1024 / 1024, 2) as total_gb
FROM emails
GROUP BY EXTRACT(YEAR FROM date_received)
ORDER BY year DESC;

-- Emails by month (last 12 months)
SELECT
    TO_CHAR(date_received, 'YYYY-MM') as month,
    COUNT(*) as email_count,
    ROUND(SUM(size_bytes)::numeric / 1024 / 1024, 2) as total_mb
FROM emails
WHERE date_received > NOW() - INTERVAL '12 months'
GROUP BY TO_CHAR(date_received, 'YYYY-MM')
ORDER BY month DESC;

-- ============================================
-- ATTACHMENT ANALYSIS
-- ============================================

-- Emails with most attachments
SELECT
    e.id,
    e.subject,
    e.sender_email,
    e.date_received,
    COUNT(a.id) as attachment_count,
    ROUND(SUM(a.size_bytes)::numeric / 1024 / 1024, 2) as total_attachments_mb
FROM emails e
JOIN attachments a ON e.id = a.email_id
GROUP BY e.id, e.subject, e.sender_email, e.date_received
ORDER BY COUNT(a.id) DESC
LIMIT 50;

-- Largest attachments
SELECT
    e.subject,
    e.sender_email,
    e.date_received,
    a.filename,
    a.mime_type,
    ROUND(a.size_bytes::numeric / 1024 / 1024, 2) as size_mb
FROM attachments a
JOIN emails e ON a.email_id = e.id
ORDER BY a.size_bytes DESC
LIMIT 100;

-- Attachment types by storage
SELECT
    CASE
        WHEN mime_type LIKE 'image/%' THEN 'Images'
        WHEN mime_type LIKE 'video/%' THEN 'Videos'
        WHEN mime_type LIKE 'application/pdf%' THEN 'PDFs'
        WHEN mime_type LIKE 'application/zip%' OR mime_type LIKE 'application/x-zip%' THEN 'Archives'
        WHEN mime_type LIKE 'application/msword%' OR mime_type LIKE 'application/vnd.openxmlformats%' THEN 'Documents'
        ELSE 'Other'
    END as file_type,
    COUNT(*) as count,
    ROUND(SUM(size_bytes)::numeric / 1024 / 1024, 2) as total_mb
FROM attachments
GROUP BY file_type
ORDER BY SUM(size_bytes) DESC;

-- ============================================
-- LABEL ANALYSIS
-- ============================================

-- Email count by label
SELECT
    label,
    COUNT(*) as count,
    ROUND(SUM(size_bytes)::numeric / 1024 / 1024, 2) as total_mb
FROM emails, unnest(labels) as label
GROUP BY label
ORDER BY COUNT(*) DESC;

-- ============================================
-- CLEANUP RECOMMENDATIONS
-- ============================================

-- Recommended for deletion: old promotional emails
SELECT
    'Old Promotional' as category,
    COUNT(*) as email_count,
    ROUND(SUM(size_bytes)::numeric / 1024 / 1024 / 1024, 2) as space_gb
FROM emails
WHERE 'CATEGORY_PROMOTIONS' = ANY(labels)
  AND date_received < NOW() - INTERVAL '6 months';

-- Recommended for deletion: old social emails
SELECT
    'Old Social' as category,
    COUNT(*) as email_count,
    ROUND(SUM(size_bytes)::numeric / 1024 / 1024 / 1024, 2) as space_gb
FROM emails
WHERE 'CATEGORY_SOCIAL' = ANY(labels)
  AND date_received < NOW() - INTERVAL '1 year';

-- Recommended for deletion: old updates/forums
SELECT
    'Old Updates/Forums' as category,
    COUNT(*) as email_count,
    ROUND(SUM(size_bytes)::numeric / 1024 / 1024 / 1024, 2) as space_gb
FROM emails
WHERE ('CATEGORY_UPDATES' = ANY(labels) OR 'CATEGORY_FORUMS' = ANY(labels))
  AND date_received < NOW() - INTERVAL '1 year';
