# Scripts

This folder contains utility scripts for setup and maintenance.

## Files

### Setup
- **[setup.sh](setup.sh)** - Automated setup script
  - Checks for Python and PostgreSQL
  - Creates virtual environment
  - Installs dependencies
  - Creates database
  - Initializes schema
  - Copies .env.example to .env

### Migration
- **[migrate_db.py](migrate_db.py)** - Database migration script
  - Fixes VARCHAR length limits
  - Handles view dependencies
  - Safe to run multiple times
  - Provides clear feedback

## Usage

### Initial Setup

```bash
# Make executable
chmod +x scripts/setup.sh

# Run setup
./scripts/setup.sh
```

### Run Migration

```bash
# Activate virtual environment first
source .venv/bin/activate

# Run migration
python scripts/migrate_db.py
```

Or with Docker:

```bash
docker-compose exec gmail-scraper python scripts/migrate_db.py
```

Or using Makefile:

```bash
make migrate
```

## Notes

- Setup script is for local installation only
- For Docker deployment, see [../docs/DOCKER_README.md](../docs/DOCKER_README.md)
- Migration script works in both local and Docker environments
