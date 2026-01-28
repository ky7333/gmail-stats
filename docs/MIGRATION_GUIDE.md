# Database Migration Guide

## Issue: "value too long for type character varying" Error

If you encounter errors like:
```
Error inserting attachments: value too long for type character varying(255)
Error processing message 19bc49d86f240ed2: value too long for type character varying(255)
```

This means some email data (filenames, names, etc.) exceeds the original varchar limits.

## Quick Fix

Run the migration script:

```bash
source .venv/bin/activate
python migrate_db.py
```

Or manually:

```bash
psql -U postgres -d gmail_stats -f migrate_varchar_limits.sql
```

## What Gets Changed

The migration increases column sizes:

### emails table
- `message_id`: VARCHAR(255) → VARCHAR(500)
- `thread_id`: VARCHAR(255) → VARCHAR(500)
- `sender_email`: VARCHAR(255) → VARCHAR(500)
- `sender_name`: VARCHAR(255) → TEXT (unlimited)
- `recipient_email`: VARCHAR(255) → VARCHAR(500)
- `recipient_name`: VARCHAR(255) → TEXT (unlimited)

### attachments table
- `filename`: VARCHAR(500) → TEXT (unlimited)
- `mime_type`: VARCHAR(100) → VARCHAR(200)
- `attachment_id`: VARCHAR(255) → VARCHAR(500)

### email_recipients table
- `email_address`: VARCHAR(255) → VARCHAR(500)
- `display_name`: VARCHAR(255) → TEXT (unlimited)

## Why This Happens

Some emails have:
- Very long attachment filenames (often auto-generated with timestamps)
- Long display names (especially with international characters)
- Long message IDs from certain email systems

Using TEXT for names and increasing varchar limits for IDs prevents these errors.

## New Installations

If you're setting up a fresh database after this fix, the schema is already updated with the correct column types. No migration needed!

## Verification

After migration, check the schema:

```sql
\d emails
\d attachments
\d email_recipients
```

Or verify with Python:

```python
from db_connection import DatabaseConnection
db = DatabaseConnection()
db.connect()
result = db.execute_query("""
    SELECT column_name, data_type, character_maximum_length 
    FROM information_schema.columns 
    WHERE table_name = 'attachments' AND column_name = 'filename'
""")
print(result)  # Should show TEXT type
db.disconnect()
```

## Troubleshooting

**"cannot alter type of a column used by a view or rule" error:**
- This happens because PostgreSQL views depend on the columns
- The migration script now automatically drops and recreates views
- If you see this error, you're using an old version of the migration script
- Solution: Use the updated `migrate_db.py` or `migrate_varchar_limits.sql`

**"relation does not exist" error during migration:**
- Make sure your database is initialized first
- Run `python main.py scrape` once to auto-initialize

**Migration fails:**
- Check PostgreSQL version (requires 9.1+)
- Verify you have ALTER TABLE privileges
- Try running as database owner

**Still getting varchar errors after migration:**
- Restart your Python script
- Verify migration actually ran: `\d emails` in psql
- Check for typos in column names

## Rollback (Not Recommended)

If you need to rollback for some reason:

```sql
BEGIN;

ALTER TABLE emails 
    ALTER COLUMN message_id TYPE VARCHAR(255),
    ALTER COLUMN thread_id TYPE VARCHAR(255),
    ALTER COLUMN sender_email TYPE VARCHAR(255),
    ALTER COLUMN sender_name TYPE VARCHAR(255),
    ALTER COLUMN recipient_email TYPE VARCHAR(255),
    ALTER COLUMN recipient_name TYPE VARCHAR(255);

ALTER TABLE attachments 
    ALTER COLUMN filename TYPE VARCHAR(500),
    ALTER COLUMN mime_type TYPE VARCHAR(100),
    ALTER COLUMN attachment_id TYPE VARCHAR(255);

ALTER TABLE email_recipients 
    ALTER COLUMN email_address TYPE VARCHAR(255),
    ALTER COLUMN display_name TYPE VARCHAR(255);

COMMIT;
```

Note: This will fail if you have data that exceeds the original limits.

## Performance Impact

**Negligible** - TEXT vs VARCHAR has minimal performance difference in PostgreSQL:
- Same storage for values under ~127 bytes
- TEXT is actually more flexible
- Indexes work the same way

## Future Updates

The init_database.sql schema has been updated with these larger limits, so new installations won't encounter this issue.
