-- Migration script to add deletion tracking columns
-- Run this to update existing database schema
-- Usage: psql -U postgres -d gmail_stats -f sql/add_deletion_tracking.sql

BEGIN;

-- Add is_deleted and deleted_at columns if they don't exist
DO $$
BEGIN
    -- Add is_deleted column
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'emails' AND column_name = 'is_deleted'
    ) THEN
        ALTER TABLE emails ADD COLUMN is_deleted BOOLEAN DEFAULT FALSE;
    END IF;

    -- Add deleted_at column
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'emails' AND column_name = 'deleted_at'
    ) THEN
        ALTER TABLE emails ADD COLUMN deleted_at TIMESTAMP;
    END IF;
END $$;

-- Create index on is_deleted for performance
CREATE INDEX IF NOT EXISTS idx_emails_is_deleted ON emails(is_deleted) WHERE is_deleted = TRUE;

-- Create index on deleted_at for purging operations
CREATE INDEX IF NOT EXISTS idx_emails_deleted_at ON emails(deleted_at) WHERE deleted_at IS NOT NULL;

COMMIT;

-- Verify changes
\d emails

SELECT 'Migration completed successfully! Added deletion tracking columns.' as status;
