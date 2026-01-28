# Deletion Tracking

## Overview

The Gmail Stats scraper now tracks when emails are deleted from Gmail and can maintain a synchronized database.

## How It Works

### Automatic Detection

When you run `python main.py scrape`, the script:

1. **Fetches all message IDs** from Gmail
2. **Compares with database** - finds emails in DB but not in Gmail
3. **Marks as deleted** - updates `is_deleted = TRUE` and sets `deleted_at`
4. **Preserves data** - keeps deleted emails in database for analysis

### Example Output

```
Found 1,234 messages to process
New messages to process: 50

⚠️  Found 15 emails deleted from Gmail
These emails exist in the database but not in Gmail anymore
✓ Marked 15 emails as deleted in database
```

## Database Schema

### New Columns

```sql
emails (
    ...existing columns...
    is_deleted BOOLEAN DEFAULT FALSE,
    deleted_at TIMESTAMP
)
```

### Indexes

Performance indexes are automatically created:
- `idx_emails_is_deleted` - Fast queries for deleted emails
- `idx_emails_deleted_at` - Fast purging operations

## Usage

### 1. Sync and Detect Deletions

Simply run your normal scrape:

```bash
python main.py scrape
```

Deleted emails are automatically detected and marked.

### 2. View Deleted Emails

Check statistics:

```bash
python main.py stats
```

Shows: `Deleted emails (marked): 15`

Query database directly:

```sql
-- View deleted emails
SELECT message_id, subject, sender_email, deleted_at 
FROM emails 
WHERE is_deleted = TRUE
ORDER BY deleted_at DESC;

-- Count by sender
SELECT sender_email, COUNT(*) as deleted_count
FROM emails
WHERE is_deleted = TRUE
GROUP BY sender_email
ORDER BY deleted_count DESC;
```

### 3. Purge Old Deleted Emails

Permanently remove emails deleted more than 30 days ago:

```bash
python main.py purge 30
```

**Interactive confirmation:**
```
Found 10 deleted emails in database
Will purge emails deleted more than 30 days ago

Are you sure you want to permanently delete these? (yes/no): yes

✓ Permanently deleted 8 emails from database
  2 deleted emails remain (deleted less than 30 days ago)
```

**Options:**
```bash
python main.py purge          # Default 30 days
python main.py purge 7        # Purge after 7 days
python main.py purge 90       # Purge after 90 days
```

## Migration for Existing Databases

If you have an existing database, add the new columns:

### Option 1: Python Script

```bash
python scripts/add_deletion_tracking.py
```

### Option 2: SQL Script

```bash
psql -U postgres -d gmail_stats -f sql/add_deletion_tracking.sql
```

### Option 3: Docker

```bash
docker-compose exec gmail-scraper python scripts/add_deletion_tracking.py
```

Or with make:

```bash
make shell
python scripts/add_deletion_tracking.py
```

## Use Cases

### 1. Track Cleanup Progress

Monitor how many emails you've deleted:

```sql
SELECT 
    DATE(deleted_at) as date,
    COUNT(*) as emails_deleted
FROM emails
WHERE is_deleted = TRUE
GROUP BY DATE(deleted_at)
ORDER BY date DESC;
```

### 2. Analyze Deleted Content

Before purging, analyze what you're deleting:

```sql
-- Storage freed by deleting emails
SELECT 
    SUM(size_bytes) / 1024 / 1024 as mb_freed
FROM emails
WHERE is_deleted = TRUE;

-- Top senders of deleted emails
SELECT 
    sender_email,
    COUNT(*) as count,
    SUM(size_bytes) / 1024 / 1024 as mb
FROM emails
WHERE is_deleted = TRUE
GROUP BY sender_email
ORDER BY mb DESC
LIMIT 10;
```

### 3. Restore Information

If you deleted something by mistake, the data is still in the database:

```sql
-- Find deleted email
SELECT id, subject, sender_email, body_plain
FROM emails
WHERE is_deleted = TRUE
AND subject LIKE '%important%';
```

### 4. Cleanup Strategy

Keep deleted emails for 30 days, then purge:

```bash
# Add to cron or scheduled task
0 3 * * * cd /app && python main.py purge 30
```

## Configuration

### Docker Cron

Update `gmail-stats-cron` to include purging:

```cron
# Scrape nightly at 2 AM
0 2 * * * root cd /app && python main.py scrape >> /app/logs/scrape.log 2>&1

# Purge monthly on 1st at 3 AM
0 3 1 * * root cd /app && python main.py purge 30 >> /app/logs/purge.log 2>&1
```

### Makefile Commands

Add convenience commands to Makefile:

```makefile
purge: ## Purge deleted emails (30 days)
	docker-compose exec gmail-scraper python main.py purge 30

purge-7: ## Purge deleted emails (7 days)
	docker-compose exec gmail-scraper python main.py purge 7
```

## Behavior Details

### What Gets Marked as Deleted

- Emails in database but **not in Gmail API response**
- Applies to **all emails**, regardless of query used
- Only marks emails not already marked as deleted

### What Doesn't Happen

- ❌ Emails are **not automatically purged**
- ❌ No data loss without explicit `purge` command
- ❌ Doesn't affect Gmail (read-only API)

### Performance

- Fast comparison using set operations
- Indexes ensure efficient queries
- Minimal overhead on scrape operation

## Best Practices

1. **Regular Sync** - Run scrape regularly to keep deletion tracking current
2. **Grace Period** - Wait 30+ days before purging (default)
3. **Backup First** - Backup database before first purge
4. **Monitor Stats** - Check `python main.py stats` regularly
5. **Analyze Before Purge** - Query deleted emails before permanent deletion

## Troubleshooting

### Migration Fails

**Error:** Column already exists

**Solution:** Already migrated - safe to ignore

### No Deletions Detected

**Possible reasons:**
1. No emails deleted from Gmail yet
2. Running with query that excludes deleted emails
3. Database and Gmail are in sync

### Purge Not Working

**Check:**
```bash
# Verify deleted emails exist
python main.py stats

# Check deleted_at dates
psql -U postgres -d gmail_stats -c "SELECT COUNT(*), MAX(deleted_at) FROM emails WHERE is_deleted = TRUE;"
```

## FAQ

**Q: Will this delete emails from Gmail?**  
A: No. The scraper uses read-only API access. It only tracks deletions you made in Gmail.

**Q: What if I restore an email in Gmail?**  
A: Next scrape will re-add it as a new email. The old deleted record remains unless purged.

**Q: Can I skip the confirmation prompt?**  
A: Not via command line, but you can modify the code to pass `confirm=True`.

**Q: Does this slow down scraping?**  
A: Minimal impact - just a set comparison and one UPDATE query.

**Q: What happens on first migration?**  
A: All existing emails have `is_deleted = FALSE` by default. Only newly detected deletions are marked.

## Examples

### Complete Workflow

```bash
# 1. Migrate existing database
python scripts/add_deletion_tracking.py

# 2. Run initial scrape
python main.py scrape

# 3. Delete some emails in Gmail web interface

# 4. Sync and detect deletions
python main.py scrape

# 5. Review deleted emails
python main.py stats
psql -U postgres -d gmail_stats -c "SELECT * FROM emails WHERE is_deleted = TRUE;"

# 6. Wait 30 days...

# 7. Purge old deleted emails
python main.py purge 30
```

### Automated Schedule

```yaml
# docker-compose.yml
environment:
  - ENABLE_PURGE=true
  - PURGE_DAYS=30
```

Then in `gmail-stats-cron`:
```cron
0 2 * * * root cd /app && python main.py scrape
0 3 1 * * root cd /app && python main.py purge 30
```

## See Also

- [README.md](../README.md) - Main documentation
- [sql/add_deletion_tracking.sql](../sql/add_deletion_tracking.sql) - SQL migration
- [scripts/add_deletion_tracking.py](../scripts/add_deletion_tracking.py) - Python migration
