#!/usr/bin/env python3
"""
Migration script to add deletion tracking columns to existing databases.
"""
import sys
import os

# Add parent directory to path to import db_connection
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db_connection import DatabaseConnection


def run_migration():
    """Add deletion tracking columns to the emails table."""
    print("=" * 60)
    print("Migration: Add Deletion Tracking")
    print("=" * 60)

    db = DatabaseConnection()
    db.connect()

    try:
        print("\nAdding deletion tracking columns...")

        # Check if columns already exist
        check_query = """
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'emails' 
            AND column_name IN ('is_deleted', 'deleted_at')
        """
        existing = db.execute_query(check_query)
        existing_cols = [row[0] for row in existing]

        if 'is_deleted' in existing_cols and 'deleted_at' in existing_cols:
            print("✓ Columns already exist - no migration needed")
            return

        # Add is_deleted column
        if 'is_deleted' not in existing_cols:
            print("  Adding is_deleted column...")
            db.cursor.execute("""
                ALTER TABLE emails 
                ADD COLUMN is_deleted BOOLEAN DEFAULT FALSE
            """)

        # Add deleted_at column
        if 'deleted_at' not in existing_cols:
            print("  Adding deleted_at column...")
            db.cursor.execute("""
                ALTER TABLE emails 
                ADD COLUMN deleted_at TIMESTAMP
            """)

        # Create indexes
        print("  Creating indexes...")
        db.cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_emails_is_deleted 
            ON emails(is_deleted) WHERE is_deleted = TRUE
        """)

        db.cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_emails_deleted_at 
            ON emails(deleted_at) WHERE deleted_at IS NOT NULL
        """)

        db.commit()

        print("\n✓ Migration completed successfully!")
        print("\nAdded columns:")
        print("  - is_deleted (BOOLEAN) - Tracks if email was deleted from Gmail")
        print("  - deleted_at (TIMESTAMP) - When email was marked as deleted")
        print("\nAdded indexes for performance")

    except Exception as e:
        db.rollback()
        print(f"\n✗ Migration failed: {e}")
        print("\nYou can also run the SQL migration manually:")
        print("  psql -U postgres -d gmail_stats -f sql/add_deletion_tracking.sql")
        sys.exit(1)
    finally:
        db.disconnect()

    print("=" * 60)


if __name__ == '__main__':
    run_migration()
