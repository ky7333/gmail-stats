#!/usr/bin/env python3
"""
Database migration script to fix varchar length issues.
Run this if you're getting "value too long for type character varying" errors.
"""
import sys
from db_connection import DatabaseConnection


def run_migration():
    """Run the varchar limits migration."""
    print("=" * 60)
    print("Database Migration: Fix VARCHAR Length Limits")
    print("=" * 60)

    db = DatabaseConnection()
    db.connect()

    try:
        print("\nRunning migration...")
        print("- Step 1: Dropping views that depend on columns...")
        print("- Step 2: Altering column types...")
        print("- Step 3: Recreating views...")

        # Step 1: Drop views that depend on the columns we're altering
        print("\n  Dropping views...")
        drop_views_queries = [
            "DROP VIEW IF EXISTS email_stats CASCADE;",
            "DROP VIEW IF EXISTS largest_emails CASCADE;",
            "DROP VIEW IF EXISTS unread_emails CASCADE;"
        ]

        for query in drop_views_queries:
            db.cursor.execute(query)

        # Step 2: Run migration queries to alter column types
        print("  Altering column types...")
        migration_queries = [
            """
            ALTER TABLE emails 
                ALTER COLUMN message_id TYPE VARCHAR(500),
                ALTER COLUMN thread_id TYPE VARCHAR(500),
                ALTER COLUMN sender_email TYPE VARCHAR(500),
                ALTER COLUMN sender_name TYPE TEXT,
                ALTER COLUMN recipient_email TYPE VARCHAR(500),
                ALTER COLUMN recipient_name TYPE TEXT;
            """,
            """
            ALTER TABLE attachments 
                ALTER COLUMN filename TYPE TEXT,
                ALTER COLUMN mime_type TYPE VARCHAR(200),
                ALTER COLUMN attachment_id TYPE VARCHAR(500);
            """,
            """
            ALTER TABLE email_recipients 
                ALTER COLUMN email_address TYPE VARCHAR(500),
                ALTER COLUMN display_name TYPE TEXT;
            """
        ]

        for query in migration_queries:
            db.cursor.execute(query)

        # Step 3: Recreate views with updated column types
        print("  Recreating views...")
        recreate_views_queries = [
            """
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
            """,
            """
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
            """,
            """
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
            """
        ]

        for query in recreate_views_queries:
            db.cursor.execute(query)

        db.commit()

        print("\n✓ Migration completed successfully!")
        print("\nUpdated column types:")
        print("  emails:")
        print("    - message_id: VARCHAR(500)")
        print("    - thread_id: VARCHAR(500)")
        print("    - sender_email: VARCHAR(500)")
        print("    - sender_name: TEXT")
        print("    - recipient_email: VARCHAR(500)")
        print("    - recipient_name: TEXT")
        print("  attachments:")
        print("    - filename: TEXT")
        print("    - mime_type: VARCHAR(200)")
        print("    - attachment_id: VARCHAR(500)")
        print("  email_recipients:")
        print("    - email_address: VARCHAR(500)")
        print("    - display_name: TEXT")

        print("\nYou can now continue scraping without varchar errors!")

    except Exception as e:
        db.rollback()
        print(f"\n✗ Migration failed: {e}")
        print("\nYou can also run the migration manually:")
        print("  psql -U postgres -d gmail_stats -f migrate_varchar_limits.sql")
        sys.exit(1)
    finally:
        db.disconnect()


if __name__ == '__main__':
    run_migration()
