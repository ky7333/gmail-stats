# SQL Files

This folder contains all SQL scripts for database initialization and analysis.

## Files

### Database Schema
- **[init_database.sql](init_database.sql)** - Complete database schema
  - Creates tables: emails, attachments, email_recipients
  - Creates indexes for performance
  - Creates views: email_stats, largest_emails, unread_emails
  - Includes triggers for auto-timestamps

### Migrations
- **[migrate_varchar_limits.sql](migrate_varchar_limits.sql)** - Fix VARCHAR length limits
  - Increases column sizes for long filenames and names
  - Handles view dependencies
  - Safe to run multiple times

### Analysis
- **[analysis_queries.sql](analysis_queries.sql)** - Pre-written analysis queries
  - Storage analysis by sender
  - Cleanup candidate queries
  - Time-based analysis
  - Attachment analysis
  - Label analysis

## Usage

### Initialize Database

```bash
psql -U postgres -d gmail_stats -f init_database.sql
```

Or let the application auto-initialize (recommended).

### Run Migration

```bash
# Using Python script (recommended)
python scripts/migrate_db.py

# Or directly with SQL
psql -U postgres -d gmail_stats -f migrate_varchar_limits.sql
```

### Run Analysis Queries

```bash
psql -U postgres -d gmail_stats -f analysis_queries.sql
```

Or open in psql and run interactively:

```bash
psql -U postgres -d gmail_stats
\i analysis_queries.sql
```

## Database Structure

See [../docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md) for complete schema documentation.
