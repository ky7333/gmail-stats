# Gmail Stats - Email Scraper and Analyzer

This tool scrapes emails from your Gmail account and stores them in a PostgreSQL database for analysis and cleanup.

## Features

- Scrapes all emails from Gmail using the Gmail API
- Stores comprehensive email data in PostgreSQL
- Handles multiple recipients (To, Cc, Bcc)
- Tracks attachments
- Provides email statistics and analytics views
- Supports incremental updates (skips already processed emails)
- Batch processing for efficiency
- **🐳 Docker deployment with automatic nightly scheduling**

## Deployment Options

### 🐳 Docker (Recommended for Automated Scheduling)

Run as a containerized service with automatic nightly scraping:

```bash
# Quick start with pre-built image
docker pull ghcr.io/YOUR_GITHUB_USERNAME/gmail-stats:latest
cp credentials.json credentials/
docker-compose up -d

# Or build locally
cp credentials.json credentials/
docker-compose up -d
```

See [DOCKER_README.md](DOCKER_README.md) for full Docker documentation.

**Benefits:**
- ✅ Automatic nightly scraping at 2 AM UTC
- ✅ PostgreSQL database included
- ✅ No local Python setup needed
- ✅ Easy production deployment
- ✅ Simple management with `make` commands
- ✅ Pre-built images via GitHub Actions (see [.github/GITHUB_ACTIONS.md](.github/GITHUB_ACTIONS.md))

### 💻 Local Installation

For manual control and development:

## Prerequisites

1. **Python 3.8+**
2. **PostgreSQL 12+**
3. **Gmail API Credentials** from Google Cloud Console

## Setup Instructions

### 1. Install PostgreSQL

If you don't have PostgreSQL installed:

```bash
# macOS
brew install postgresql@14
brew services start postgresql@14

# Create database
createdb gmail_stats
```

### 2. Initialize Database

**Note: Database initialization now happens automatically!**

The database schema is automatically initialized when you first connect. The script detects if the tables exist and runs `init_database.sql` if needed.

If you prefer to initialize manually, you can still run:

```bash
psql -U postgres -d gmail_stats -f sql/init_database.sql
```

Or manually:

```bash
psql -U postgres
CREATE DATABASE gmail_stats;
\c gmail_stats
\i sql/init_database.sql
```

### 3. Get Gmail API Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable the Gmail API:
   - Go to "APIs & Services" > "Library"
   - Search for "Gmail API"
   - Click "Enable"
4. Create OAuth 2.0 credentials:
   - Go to "APIs & Services" > "Credentials"
   - Click "Create Credentials" > "OAuth client ID"
   - Choose "Desktop app" as application type
   - Download the credentials JSON file
   - Rename it to `credentials.json` and place it in the project root

### 4. Configure Environment Variables

Edit the `.env` file with your database credentials:

```bash
DB_HOST=localhost
DB_PORT=5432
DB_NAME=gmail_stats
DB_USER=postgres
DB_PASSWORD=your_password_here

GMAIL_CREDENTIALS_FILE=credentials.json
```

### 5. Install Python Dependencies

```bash
# Activate virtual environment (recommended)
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Usage

### Scrape All Emails

```bash
python main.py scrape
```

### Scrape with Filters

```bash
# Scrape only inbox
python main.py scrape 'in:inbox'

# Scrape from specific sender
python main.py scrape 'from:newsletter@example.com'

# Scrape emails after a date
python main.py scrape 'after:2024/01/01'

# Limit number of emails
python main.py scrape 'in:inbox' 1000

# Complex queries
python main.py scrape 'has:attachment larger:5M'
```

### View Statistics

```bash
python main.py stats
```

## Database Schema

### Tables

- **emails**: Main email table with all message data
- **attachments**: Attachment metadata
- **email_recipients**: All recipients (to, cc, bcc) for each email

### Views

- **email_stats**: Statistics grouped by sender
- **largest_emails**: Top 100 largest emails
- **unread_emails**: All unread emails

### Useful Queries

```sql
-- Find emails taking up the most space
SELECT sender_email, subject, size_bytes / 1024 / 1024 as size_mb
FROM emails
ORDER BY size_bytes DESC
LIMIT 20;

-- Count emails by sender
SELECT sender_email, COUNT(*) as count
FROM emails
GROUP BY sender_email
ORDER BY count DESC;

-- Find old unread emails
SELECT subject, sender_email, date_received
FROM emails
WHERE is_read = FALSE 
  AND date_received < NOW() - INTERVAL '1 year'
ORDER BY date_received;

-- Emails with large attachments
SELECT e.subject, e.sender_email, e.date_received, a.filename, a.size_bytes / 1024 / 1024 as size_mb
FROM emails e
JOIN attachments a ON e.id = a.email_id
WHERE a.size_bytes > 5 * 1024 * 1024
ORDER BY a.size_bytes DESC;

-- Most common senders
SELECT * FROM email_stats LIMIT 20;

-- Space used by sender
SELECT sender_email, 
       SUM(size_bytes) / 1024 / 1024 / 1024 as total_gb,
       COUNT(*) as email_count
FROM emails
GROUP BY sender_email
ORDER BY total_gb DESC;
```

## Notes

- **First Run**: On the first run, you'll be prompted to authorize the application in your browser
- **Rate Limiting**: Gmail API has rate limits. The script handles this automatically
- **Incremental Updates**: The script skips emails already in the database, so you can run it multiple times
- **Large Mailboxes**: For mailboxes with many emails (100k+), the initial scrape may take several hours

## Cleanup Workflow

1. Run the scraper to populate the database
2. Query the database to identify emails to delete:
   - Old newsletters
   - Large emails with attachments
   - Emails from specific senders
3. Use the Gmail web interface or API to delete identified emails
4. Empty trash to free up space

## Security

- Keep your `.env` file and `credentials.json` secret
- Never commit these files to version control
- The `.gitignore` file is configured to exclude them

## Troubleshooting

### "value too long for type character varying" errors

If you see errors like:
```
Error inserting attachments: value too long for type character varying(255)
```

Some emails have very long filenames or names. Fix it by running the migration:
```bash
source .venv/bin/activate
python migrate_db.py
```

See [MIGRATION_GUIDE.md](MIGRATION_GUIDE.md) for details.

### "Credentials file not found"
Make sure `credentials.json` is in the project root directory.

### Database connection errors
Check your `.env` file and ensure PostgreSQL is running:
```bash
brew services list  # macOS
```

### Gmail API errors
- Check that Gmail API is enabled in Google Cloud Console
- Verify your OAuth consent screen is configured
- Make sure you're using the correct credentials file

## License

MIT License - feel free to use and modify as needed.

## Documentation

Complete documentation is organized in the `docs/` folder:

- **[docs/QUICKSTART.md](docs/QUICKSTART.md)** - Quick start guide (5 min setup)
- **[docs/DOCKER_README.md](docs/DOCKER_README.md)** - Docker deployment guide
- **[docs/CREDENTIALS_SETUP.md](docs/CREDENTIALS_SETUP.md)** - Gmail API setup
- **[docs/DELETION_TRACKING.md](docs/DELETION_TRACKING.md)** - Email deletion tracking
- **[docs/MIGRATION_GUIDE.md](docs/MIGRATION_GUIDE.md)** - Database migrations
- **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)** - System architecture
- **[docs/PROJECT_SUMMARY.md](docs/PROJECT_SUMMARY.md)** - Project overview
- **[docs/CHANGELOG.md](docs/CHANGELOG.md)** - Change history

See also:
- **[.github/GITHUB_ACTIONS.md](.github/GITHUB_ACTIONS.md)** - CI/CD documentation
- **[Makefile](Makefile)** - Available commands (`make help`)
- **[sql/](sql/)** - Database schemas and queries
- **[scripts/](scripts/)** - Setup and migration scripts

