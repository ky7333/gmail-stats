# Gmail Stats - Quick Start Guide

## 🚀 Quick Setup (5 minutes)

### Step 1: Get Gmail API Credentials
1. Go to https://console.cloud.google.com/
2. Create a new project
3. Enable Gmail API
4. Create OAuth 2.0 credentials (Desktop app)
5. Download as `credentials.json` and place in project root

### Step 2: Setup Database & Environment
```bash
# Edit database credentials
nano .env

# Run automated setup
./setup.sh
```

Or manually:
```bash
# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create PostgreSQL database
createdb gmail_stats

# Note: Database schema is auto-initialized on first connection!
# You don't need to manually run init_database.sql
```

### Step 3: Scrape Your Emails
```bash
# Activate virtual environment
source .venv/bin/activate

# Scrape all emails (database auto-initializes on first run)
python main.py scrape

# Or scrape with filters
python main.py scrape 'in:inbox'
python main.py scrape 'after:2024/01/01'
```

First run will:
- Open browser for Gmail authorization
- Automatically initialize database schema if needed

### Step 4: Analyze Your Mailbox
```bash
# Quick stats
python main.py stats

# Detailed analysis (generates CSV files)
python analyze.py
```

## 📊 Common Use Cases

### Find emails to delete
```bash
# Generate analysis reports
python analyze.py

# Review generated CSV files:
# - storage_by_sender.csv
# - automated_senders.csv  
# - large_emails_with_attachments.csv
```

### Custom queries
```bash
# Connect to database
psql -U postgres -d gmail_stats

# Run queries from analysis_queries.sql
\i analysis_queries.sql
```

### Keep scraping updated
```bash
# Run periodically to catch new emails
python main.py scrape
# Only new emails are processed
```

## 🔍 Example Queries

### Find largest emails
```sql
SELECT subject, sender_email, 
       size_bytes / 1024 / 1024 as size_mb
FROM emails
ORDER BY size_bytes DESC
LIMIT 20;
```

### Emails from a specific sender
```sql
SELECT COUNT(*), 
       SUM(size_bytes) / 1024 / 1024 as total_mb
FROM emails
WHERE sender_email = 'example@gmail.com';
```

### Old unread emails
```sql
SELECT subject, sender_email, date_received
FROM emails
WHERE is_read = FALSE 
  AND date_received < NOW() - INTERVAL '1 year'
ORDER BY date_received;
```

## 🧹 Cleanup Workflow

1. **Analyze**: Run `python analyze.py` to generate reports
2. **Identify**: Review CSV files and database queries
3. **Filter**: Use Gmail search to find emails to delete:
   - `from:sender@example.com older_than:1y`
   - `has:attachment larger:5M`
   - `category:promotions older_than:6m`
4. **Delete**: Select all → Delete in Gmail web interface
5. **Empty Trash**: Don't forget to empty trash to free space!
6. **Re-scrape**: Run `python main.py scrape` to update database

## 📁 Files Overview

| File | Purpose |
|------|---------|
| `main.py` | Main scraper script |
| `analyze.py` | Generate analysis reports |
| `gmail_scraper.py` | Gmail API interface |
| `db_connection.py` | Database operations |
| `init_database.sql` | Database schema |
| `analysis_queries.sql` | Useful SQL queries |
| `.env` | Database credentials |
| `credentials.json` | Gmail API credentials |

## ⚙️ Configuration

Edit `.env` file:
```bash
DB_HOST=localhost
DB_PORT=5432
DB_NAME=gmail_stats
DB_USER=postgres
DB_PASSWORD=your_password

GMAIL_CREDENTIALS_FILE=credentials.json
```

## 🆘 Troubleshooting

**"No module named 'google'"**
```bash
source .venv/bin/activate
pip install -r requirements.txt
```

**"credentials.json not found"**
- Download from Google Cloud Console
- Place in project root directory

**"Database connection error"**
- Check PostgreSQL is running: `brew services list`
- Verify credentials in `.env`
- Create database: `createdb gmail_stats`

**Gmail API quota exceeded**
- Wait an hour
- Gmail API allows 1 billion quota units per day
- Each email fetch costs ~5 units

## 🎯 Tips

- **Large mailboxes**: First scrape may take hours for 100k+ emails
- **Incremental updates**: Re-run anytime, only new emails processed
- **Filters**: Use Gmail search syntax for targeted scraping
- **Batch processing**: Script commits every 100 emails (safe to interrupt)

## 📖 More Info

See `README.md` for detailed documentation.
