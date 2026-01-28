# Project Structure

This document describes the organization of the Gmail Stats project.

## Root Directory Structure

```
gmail-stats/
├── README.md                   # Main documentation (start here)
├── requirements.txt            # Python dependencies
├── Dockerfile                  # Container definition
├── docker-compose.yml          # Multi-container orchestration
├── docker-entrypoint.sh        # Container startup script
├── gmail-stats-cron            # Cron schedule for nightly runs
├── Makefile                    # Convenience commands (run 'make help')
│
├── Core Application
│   ├── main.py                 # Main entry point & CLI
│   ├── gmail_scraper.py        # Gmail API wrapper
│   ├── db_connection.py        # Database operations
│   └── analyze.py              # Analysis & reporting
│
├── Configuration
│   ├── .env                    # Environment variables (gitignored)
│   ├── .env.example            # Environment template
│   ├── .env.docker             # Docker environment template
│   ├── .gitignore              # Git ignore rules
│   └── .dockerignore           # Docker ignore rules
│
├── docs/                       # 📚 All Documentation
│   ├── README.md               # Documentation index
│   ├── QUICKSTART.md           # 5-minute quick start
│   ├── DOCKER_README.md        # Docker deployment guide
│   ├── CREDENTIALS_SETUP.md    # Gmail API setup
│   ├── ARCHITECTURE.md         # System architecture
│   ├── MIGRATION_GUIDE.md      # Database migrations
│   ├── PROJECT_SUMMARY.md      # Project overview
│   ├── CHANGELOG.md            # Change history
│   ├── DOCKER_QUICKSTART.txt   # Docker quick reference
│   └── DOCKER_COMPLETE.txt     # Complete Docker guide
│
├── sql/                        # 🗄️  Database Scripts
│   ├── README.md               # SQL documentation
│   ├── init_database.sql       # Complete database schema
│   ├── migrate_varchar_limits.sql  # Schema migration
│   └── analysis_queries.sql    # Pre-written queries
│
├── scripts/                    # 🔧 Utility Scripts
│   ├── README.md               # Scripts documentation
│   ├── setup.sh                # Automated setup
│   └── migrate_db.py           # Database migration tool
│
├── .github/                    # ⚙️  CI/CD Configuration
│   ├── workflows/
│   │   ├── docker-build.yml    # Main build workflow
│   │   └── docker-weekly.yml   # Weekly rebuild
│   ├── dependabot.yml          # Dependency auto-updates
│   ├── GITHUB_ACTIONS.md       # CI/CD documentation
│   └── GITHUB_ACTIONS_QUICKSTART.txt
│
├── credentials/                # 🔐 OAuth Credentials (gitignored)
├── logs/                       # 📝 Application Logs
├── backups/                    # 💾 Database Backups
└── .venv/                      # Python Virtual Environment
```

## Quick Navigation

### I want to...

- **Get started** → `README.md` → `docs/QUICKSTART.md`
- **Deploy with Docker** → `docs/DOCKER_README.md`
- **Setup Gmail API** → `docs/CREDENTIALS_SETUP.md`
- **Understand the system** → `docs/ARCHITECTURE.md`
- **Fix database errors** → `docs/MIGRATION_GUIDE.md` or `scripts/migrate_db.py`
- **Use CI/CD** → `.github/GITHUB_ACTIONS.md`
- **Run SQL queries** → `sql/analysis_queries.sql`
- **See commands** → `make help`

## Organization Principles

✅ **Core code in root** - Easy to find main application files
✅ **Docs in /docs** - All documentation in one place
✅ **SQL in /sql** - Database-related files together
✅ **Scripts in /scripts** - Utility tools separated
✅ **Clear README files** - Each directory documents itself

## Benefits

- **Clean root directory** - Only essential files visible
- **Logical grouping** - Related files together
- **Easy navigation** - Clear hierarchy
- **Well documented** - README in each directory
- **Git-friendly** - Proper .gitignore organization
