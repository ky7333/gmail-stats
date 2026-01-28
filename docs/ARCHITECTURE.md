# System Architecture

## Overview
```
┌─────────────────────────────────────────────────────────────────┐
│                         Gmail Account                           │
│                      (Email Data Source)                        │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             │ Gmail API
                             │ OAuth 2.0
                             ↓
┌─────────────────────────────────────────────────────────────────┐
│                      gmail_scraper.py                           │
│  • Authenticates with Gmail API                                 │
│  • Lists message IDs                                            │
│  • Fetches full email content                                   │
│  • Parses headers, body, attachments                            │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             │ Parsed Email Data
                             ↓
┌─────────────────────────────────────────────────────────────────┐
│                        main.py                                  │
│  • Orchestrates scraping process                                │
│  • Batch processing (100 emails/commit)                         │
│  • Progress tracking                                            │
│  • Incremental updates                                          │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             │ Email Objects
                             ↓
┌─────────────────────────────────────────────────────────────────┐
│                    db_connection.py                             │
│  • Database connection management                               │
│  • Insert/update operations                                     │
│  • Transaction handling                                         │
│  • Query execution                                              │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             │ SQL Queries
                             ↓
┌─────────────────────────────────────────────────────────────────┐
│                    PostgreSQL Database                          │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │ emails                                                    │ │
│  │ • message_id (unique)                                     │ │
│  │ • subject, sender, recipient                              │ │
│  │ • body_plain, body_html                                   │ │
│  │ • date_received, size_bytes                               │ │
│  │ • labels[], is_read, is_starred                           │ │
│  └───────────────────────────────────────────────────────────┘ │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │ email_recipients                                          │ │
│  │ • email_id → emails.id                                    │ │
│  │ • recipient_type (to/cc/bcc)                              │ │
│  │ • email_address, display_name                             │ │
│  └───────────────────────────────────────────────────────────┘ │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │ attachments                                               │ │
│  │ • email_id → emails.id                                    │ │
│  │ • filename, mime_type                                     │ │
│  │ • size_bytes, attachment_id                               │ │
│  └───────────────────────────────────────────────────────────┘ │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             │ SQL Queries
                             ↓
┌─────────────────────────────────────────────────────────────────┐
│                      analyze.py                                 │
│  • Storage analysis                                             │
│  • Cleanup candidates identification                            │
│  • Attachment analysis                                          │
│  • Time trends                                                  │
│  • CSV export                                                   │
└─────────────────────────────────────────────────────────────────┘
```

## Data Flow

### 1. Initial Setup
```
User → Google Cloud Console
  ↓
Download credentials.json
  ↓
Configure .env file
  ↓
Run init_database.sql
  ↓
Database schema created
```

### 2. Email Scraping Flow
```
main.py scrape
  ↓
GmailScraper.authenticate()
  ↓ (First time: Browser OAuth flow)
token.json saved
  ↓
GmailScraper.list_messages()
  ↓
[message_id_1, message_id_2, ...]
  ↓
For each message_id:
  ↓
  GmailScraper.get_message(id)
    ↓
    Parse headers, body, attachments
    ↓
    Return email_data dict
  ↓
  DatabaseConnection.insert_email()
    ↓
    INSERT into emails table
    ↓
    Return email_id
  ↓
  DatabaseConnection.insert_recipients()
    ↓
    INSERT into email_recipients
  ↓
  DatabaseConnection.insert_attachments()
    ↓
    INSERT into attachments
  ↓
  Commit every 100 emails
  ↓
All emails processed
```

### 3. Analysis Flow
```
analyze.py
  ↓
DatabaseConnection.connect()
  ↓
Execute analysis queries
  ↓
┌─────────────────┬─────────────────┬──────────────────┐
│ Storage         │ Cleanup         │ Attachments      │
│ Analysis        │ Candidates      │ Analysis         │
└─────────────────┴─────────────────┴──────────────────┘
  ↓                 ↓                 ↓
Print to console + Export CSV files
  ↓
storage_by_sender.csv
automated_senders.csv
large_emails_with_attachments.csv
```

## Database Schema

```
┌──────────────────────────────────────────────┐
│                 emails                       │
├──────────────────────────────────────────────┤
│ id (PK)                                      │
│ message_id (UNIQUE)                          │
│ thread_id                                    │
│ subject                                      │
│ sender_email                                 │
│ sender_name                                  │
│ recipient_email                              │
│ recipient_name                               │
│ date_received                                │
│ date_sent                                    │
│ body_plain                                   │
│ body_html                                    │
│ snippet                                      │
│ labels (array)                               │
│ size_bytes                                   │
│ is_read, is_starred, is_important            │
│ has_attachments                              │
│ created_at, updated_at                       │
└──────────────────┬───────────────────────────┘
                   │
         ┌─────────┴──────────┐
         │                    │
         ↓                    ↓
┌────────────────────┐  ┌──────────────────┐
│ email_recipients   │  │  attachments     │
├────────────────────┤  ├──────────────────┤
│ id (PK)            │  │ id (PK)          │
│ email_id (FK)      │  │ email_id (FK)    │
│ recipient_type     │  │ filename         │
│ email_address      │  │ mime_type        │
│ display_name       │  │ size_bytes       │
│ created_at         │  │ attachment_id    │
└────────────────────┘  │ created_at       │
                        └──────────────────┘
```

## File Structure

```
gmail-stats/
├── main.py                 # Main scraper script
├── gmail_scraper.py        # Gmail API wrapper
├── db_connection.py        # Database operations
├── analyze.py              # Analysis & reporting
│
├── init_database.sql       # Database schema
├── analysis_queries.sql    # Pre-written SQL queries
│
├── requirements.txt        # Python dependencies
├── .env                    # Configuration (gitignored)
├── .env.example            # Configuration template
├── .gitignore              # Git ignore rules
│
├── README.md               # Full documentation
├── QUICKSTART.md           # Quick start guide
├── ARCHITECTURE.md         # This file
├── setup.sh                # Automated setup script
│
├── credentials.json        # Gmail OAuth (gitignored)
└── token.json             # OAuth token (gitignored)
```

## Key Features

### Incremental Updates
- Tracks processed message IDs
- Only fetches new emails on subsequent runs
- Safe to interrupt and resume

### Batch Processing
- Commits every 100 emails
- Progress tracking with ETA
- Error handling per email

### Comprehensive Data Storage
- Full email content (headers, body, attachments)
- Multiple recipients support (to/cc/bcc)
- Gmail labels and flags
- Size tracking for cleanup analysis

### Analytics Views
- `email_stats`: Aggregated statistics by sender
- `largest_emails`: Top 100 largest emails
- `unread_emails`: All unread messages

## Typical Workflow

```
┌─────────────────────────────────────────────────────────────┐
│ 1. Initial Setup                                            │
│    • Get Gmail credentials                                  │
│    • Setup database                                         │
│    • Configure .env                                         │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│ 2. Scrape Emails                                            │
│    python main.py scrape                                    │
│    • First run: OAuth authorization                         │
│    • Fetches all emails                                     │
│    • Stores in database                                     │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│ 3. Analyze Data                                             │
│    python analyze.py                                        │
│    • Generates reports                                      │
│    • Exports CSV files                                      │
│    • Identifies cleanup candidates                          │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│ 4. Review & Cleanup                                         │
│    • Review CSV exports                                     │
│    • Run custom SQL queries                                 │
│    • Use Gmail to delete identified emails                  │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│ 5. Maintain                                                 │
│    • Re-run scraper periodically                            │
│    • Only new emails are processed                          │
│    • Keep analysis up to date                               │
└─────────────────────────────────────────────────────────────┘
```

## Performance Notes

- **Gmail API Rate Limits**: 1 billion quota units/day
- **Fetch Cost**: ~5 units per email
- **Batch Size**: 100 emails per commit
- **Typical Speed**: 10-20 emails/second
- **Large Mailboxes**: 100k emails = ~2-3 hours

## Security Considerations

- **OAuth 2.0**: Secure authentication, no password storage
- **Read-only Access**: Uses gmail.readonly scope
- **Credentials**: Never commit .env or credentials.json
- **Database**: Local PostgreSQL, configurable credentials
- **Token Storage**: token.json stores refresh token locally
