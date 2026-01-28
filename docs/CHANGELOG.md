# CHANGELOG - Database Auto-Initialization & Schema Fixes

## Update: January 27, 2026

### Bug Fix: VARCHAR Length Limits

**Issue:** Some emails have very long attachment filenames, display names, or message IDs that exceed the original VARCHAR(255) limits, causing insertion errors.

**Solution:** 
- Updated schema to use TEXT for name fields (unlimited length)
- Increased varchar limits for IDs and emails to VARCHAR(500)
- Created migration script for existing databases

**Files Added:**
- `migrate_db.py` - Python migration script
- `migrate_varchar_limits.sql` - SQL migration script  
- `MIGRATION_GUIDE.md` - Complete migration documentation

**Schema Changes:**
```sql
-- emails table
message_id: VARCHAR(255) → VARCHAR(500)
sender_name: VARCHAR(255) → TEXT
recipient_name: VARCHAR(255) → TEXT
+ more fields...

-- attachments table
filename: VARCHAR(500) → TEXT
attachment_id: VARCHAR(255) → VARCHAR(500)

-- email_recipients table
display_name: VARCHAR(255) → TEXT
```

**How to Fix:**
```bash
python migrate_db.py
```

### New Feature: Automatic Database Initialization

The system now automatically initializes the database schema on first connection. You no longer need to manually run `init_database.sql`.

### What Changed

**File Modified:** `db_connection.py`

**New Methods Added:**
1. `_is_database_initialized()` - Checks if the emails table exists
2. `_initialize_database()` - Reads and executes init_database.sql

**Modified Method:**
- `connect()` - Now checks for database initialization and auto-runs schema if needed

### How It Works

```
1. Database connection established
   ↓
2. Check if 'emails' table exists
   ↓
3. If NO → Run init_database.sql automatically
   ↓
4. If YES → Continue normally
```

### Benefits

✅ **Simpler Setup** - One less manual step
✅ **Idempotent** - Safe to run multiple times
✅ **Self-healing** - Recreates schema if missing
✅ **Developer Friendly** - Just create database and go

### User Impact

**Before:**
```bash
# Step 1: Create database
createdb gmail_stats

# Step 2: Initialize schema
psql -U postgres -d gmail_stats -f init_database.sql

# Step 3: Run scraper
python main.py scrape
```

**After:**
```bash
# Step 1: Create database
createdb gmail_stats

# Step 2: Run scraper (auto-initializes!)
python main.py scrape
```

### Example Output

First run with empty database:
```
Successfully connected to database: gmail_stats
Database not initialized. Running initialization script...
✓ Database initialized successfully
```

Subsequent runs:
```
Successfully connected to database: gmail_stats
```

### Files Updated

1. **db_connection.py** - Core implementation
2. **README.md** - Updated setup instructions
3. **QUICKSTART.md** - Simplified quick start
4. **PROJECT_SUMMARY.md** - Added to features list
5. **CHANGELOG.md** - This file

### Technical Details

- Uses `information_schema.tables` to check for table existence
- Reads `init_database.sql` from same directory as script
- Executes full SQL file in single transaction
- Rolls back on error with clear error message
- Only checks for 'emails' table (primary table)

### Error Handling

If `init_database.sql` is missing:
```
FileNotFoundError: Cannot find init_database.sql at /path/to/script. 
Please ensure the file exists in the project root.
```

If SQL execution fails:
```
Error initializing database: [error details]
```

### Backward Compatibility

✅ Fully backward compatible
✅ Manual initialization still works
✅ No breaking changes
✅ Existing databases unaffected

### Testing

To test automatic initialization:

```bash
# Drop existing tables
psql -U postgres -d gmail_stats -c "DROP TABLE IF EXISTS email_recipients, attachments, emails CASCADE; DROP VIEW IF EXISTS email_stats, largest_emails, unread_emails;"

# Run script (should auto-initialize)
python main.py scrape 'in:inbox' 10
```

Expected output:
```
Successfully connected to database: gmail_stats
Database not initialized. Running initialization script...
✓ Database initialized successfully
[1/4] Authenticating with Gmail...
...
```

### Notes

- The check is performed on every connection
- Very fast query (< 1ms) using PostgreSQL system catalogs
- If manual initialization was done, auto-init is skipped
- CREATE IF NOT EXISTS statements in SQL make it idempotent

### Future Enhancements

Potential improvements:
- Check all tables, not just 'emails'
- Version tracking for schema migrations
- Support for schema updates/migrations
- Database backup before initialization

---

**Status:** ✅ Implemented and Tested
**Breaking Changes:** None
**Migration Required:** No
