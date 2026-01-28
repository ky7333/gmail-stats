# Gmail Stats - Docker Deployment

Run Gmail stats scraper in a Docker container with automatic nightly scheduling.

## 🚀 Quick Start

### Prerequisites

1. **Docker & Docker Compose** installed
2. **Gmail API credentials** (credentials.json)
3. **OAuth token** (token.json) - optional, will be created on first run

### Deployment Options

You can either:
- **Option A**: Use pre-built images from GitHub Container Registry (recommended)
- **Option B**: Build locally from source

#### Option A: Pre-built Image (Recommended)

```bash
# Pull the latest image
docker pull ghcr.io/YOUR_GITHUB_USERNAME/gmail-stats:latest

# Update docker-compose.yml to use the image
# Change 'build: .' to:
# image: ghcr.io/YOUR_GITHUB_USERNAME/gmail-stats:latest

# Then start normally
docker-compose up -d
```

**Benefits:**
- Faster deployment (no build time)
- Automatically built and tested via CI/CD
- Multi-architecture support (AMD64 + ARM64)
- Weekly security updates

See [.github/GITHUB_ACTIONS.md](.github/GITHUB_ACTIONS.md) for details.

#### Option B: Build Locally

Use the default docker-compose.yml which builds from source.

### Setup Steps

#### 1. Create credentials directory

```bash
mkdir -p credentials logs
```

#### 2. Copy your Gmail credentials

```bash
cp /path/to/your/credentials.json credentials/
```

If you already have a token.json (from previous OAuth authentication):
```bash
cp /path/to/your/token.json credentials/
```

#### 3. Configure environment

Edit `docker-compose.yml` or create `.env` file:

```bash
# Database password
DB_PASSWORD=your_secure_password_here

# Run scrape immediately on container startup (optional)
RUN_ON_STARTUP=true

# Timezone for cron schedule (optional)
TZ=America/New_York
```

#### 4. Build and start

```bash
docker-compose up -d
```

That's it! The scraper will run automatically every night at 2 AM UTC.

## 📋 Usage

### View logs

```bash
# Real-time logs
docker-compose logs -f gmail-scraper

# Scrape logs
tail -f logs/scrape.log
```

### Run manual scrape

```bash
# Inside the container
docker-compose exec gmail-scraper python main.py scrape

# Or from host
docker-compose exec gmail-scraper python main.py scrape 'in:inbox'
```

### View stats

```bash
docker-compose exec gmail-scraper python main.py stats
```

### Run analysis

```bash
docker-compose exec gmail-scraper python analyze.py
```

### Access database directly

```bash
docker-compose exec postgres psql -U postgres -d gmail_stats
```

### Stop services

```bash
docker-compose down
```

### Stop and remove data

```bash
docker-compose down -v
```

## ⚙️ Configuration

### Cron Schedule

Default: `0 2 * * *` (2 AM UTC daily)

To change, edit `gmail-stats-cron` file before building:

```cron
# Every 6 hours
0 */6 * * * root cd /app && /usr/local/bin/python main.py scrape >> /app/logs/scrape.log 2>&1

# Every day at midnight
0 0 * * * root cd /app && /usr/local/bin/python main.py scrape >> /app/logs/scrape.log 2>&1

# Every Monday at 3 AM
0 3 * * 1 root cd /app && /usr/local/bin/python main.py scrape >> /app/logs/scrape.log 2>&1
```

Then rebuild:
```bash
docker-compose build
docker-compose up -d
```

### Environment Variables

In `docker-compose.yml`:

```yaml
environment:
  - DB_HOST=postgres
  - DB_PORT=5432
  - DB_NAME=gmail_stats
  - DB_USER=postgres
  - DB_PASSWORD=your_password
  - RUN_ON_STARTUP=true        # Run scrape on startup
  - TZ=America/New_York        # Timezone for cron
```

### Volume Mounts

```yaml
volumes:
  - ./credentials:/app/credentials    # Gmail credentials
  - ./logs:/app/logs                  # Application logs
```

## 🔐 OAuth Authentication

### First Run (Interactive)

If you don't have token.json yet, you need to authenticate interactively once:

```bash
# Run container interactively
docker-compose run --rm gmail-scraper bash

# Inside container, run scraper
python main.py scrape 'in:inbox' 10

# This will fail but show you a URL to visit
# Copy the URL and open in your browser
# Authorize the app
# Copy the authorization code
```

**Better approach:** Authenticate locally first, then copy token.json:

```bash
# On your local machine (outside Docker)
source .venv/bin/activate
python main.py scrape 'in:inbox' 10

# After OAuth completes, copy token
cp token.json credentials/

# Now Docker will use the token
docker-compose up -d
```

### Token Persistence

The token.json is stored in the `credentials/` volume and persists across container restarts.

## 🐳 Standalone Docker (without Docker Compose)

### Build image

```bash
docker build -t gmail-stats:latest .
```

### Run with external database

```bash
docker run -d \
  --name gmail-stats \
  -v $(pwd)/credentials:/app/credentials \
  -v $(pwd)/logs:/app/logs \
  -e DB_HOST=your-db-host \
  -e DB_PORT=5432 \
  -e DB_NAME=gmail_stats \
  -e DB_USER=postgres \
  -e DB_PASSWORD=your_password \
  -e RUN_ON_STARTUP=true \
  gmail-stats:latest
```

### Run manual scrape

```bash
docker run --rm \
  -v $(pwd)/credentials:/app/credentials \
  -e DB_HOST=your-db-host \
  -e DB_PORT=5432 \
  -e DB_NAME=gmail_stats \
  -e DB_USER=postgres \
  -e DB_PASSWORD=your_password \
  gmail-stats:latest \
  python main.py scrape
```

## 📊 Monitoring

### Check cron is running

```bash
docker-compose exec gmail-scraper ps aux | grep cron
```

### View cron logs

```bash
docker-compose exec gmail-scraper tail -f /var/log/cron.log
```

### Check last scrape

```bash
docker-compose exec gmail-scraper tail -n 50 /app/logs/scrape.log
```

### Database status

```bash
docker-compose exec postgres psql -U postgres -d gmail_stats -c "SELECT COUNT(*) FROM emails;"
```

## 🛠️ Troubleshooting

### Container won't start

```bash
# Check logs
docker-compose logs gmail-scraper

# Common issues:
# - Database not ready: increase healthcheck retries
# - Missing credentials.json
# - Wrong database password
```

### Cron not running

```bash
# Check cron service
docker-compose exec gmail-scraper service cron status

# Restart cron
docker-compose exec gmail-scraper service cron restart

# Check cron file syntax
docker-compose exec gmail-scraper cat /etc/cron.d/gmail-stats-cron
```

### OAuth token expired

```bash
# Remove old token
rm credentials/token.json

# Re-authenticate (see OAuth Authentication section)
```

### Database connection issues

```bash
# Test database connection
docker-compose exec gmail-scraper psql -h postgres -U postgres -d gmail_stats

# Check database logs
docker-compose logs postgres
```

### Run migration

```bash
docker-compose exec gmail-scraper python migrate_db.py
```

## 🔄 Updates

### Update application code

```bash
# Stop container
docker-compose down

# Rebuild with new code
docker-compose build --no-cache

# Start again
docker-compose up -d
```

### Update dependencies

Edit `requirements.txt`, then:

```bash
docker-compose build --no-cache
docker-compose up -d
```

## 📦 Backup & Restore

### Backup database

```bash
# Backup to file
docker-compose exec postgres pg_dump -U postgres gmail_stats > backup.sql

# Or with Docker
docker-compose exec -T postgres pg_dump -U postgres gmail_stats | gzip > backup-$(date +%Y%m%d).sql.gz
```

### Restore database

```bash
# From file
docker-compose exec -T postgres psql -U postgres gmail_stats < backup.sql

# From compressed
gunzip -c backup-20260127.sql.gz | docker-compose exec -T postgres psql -U postgres gmail_stats
```

### Backup credentials

```bash
tar -czf gmail-stats-backup.tar.gz credentials/ logs/
```

## 🌐 Production Deployment

### Use secrets for passwords

```yaml
services:
  gmail-scraper:
    environment:
      - DB_PASSWORD_FILE=/run/secrets/db_password
    secrets:
      - db_password

secrets:
  db_password:
    file: ./secrets/db_password.txt
```

### Use external database

```yaml
services:
  gmail-scraper:
    environment:
      - DB_HOST=your-rds-endpoint.amazonaws.com
      - DB_PORT=5432
```

### Add health check

```yaml
services:
  gmail-scraper:
    healthcheck:
      test: ["CMD-SHELL", "python -c 'import sys; sys.exit(0)'"]
      interval: 30s
      timeout: 10s
      retries: 3
```

### Resource limits

```yaml
services:
  gmail-scraper:
    deploy:
      resources:
        limits:
          cpus: '1'
          memory: 512M
        reservations:
          cpus: '0.5'
          memory: 256M
```

## 📝 Example Production Setup

```yaml
version: '3.8'

services:
  gmail-scraper:
    image: your-registry/gmail-stats:latest
    container_name: gmail-stats-prod
    environment:
      - DB_HOST=your-db.example.com
      - DB_PORT=5432
      - DB_NAME=gmail_stats
      - DB_USER=gmail_app
      - DB_PASSWORD_FILE=/run/secrets/db_password
      - TZ=America/New_York
      - RUN_ON_STARTUP=false
    volumes:
      - /secure/path/credentials:/app/credentials:ro
      - gmail-logs:/app/logs
    secrets:
      - db_password
    restart: always
    deploy:
      resources:
        limits:
          memory: 512M
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"

secrets:
  db_password:
    external: true

volumes:
  gmail-logs:
    driver: local
```

## 🎯 Best Practices

1. **Never commit credentials** - use volumes
2. **Rotate OAuth tokens** - periodically refresh
3. **Monitor logs** - set up log aggregation
4. **Backup database** - regular automated backups
5. **Use secrets** - for production passwords
6. **Resource limits** - prevent runaway containers
7. **Health checks** - monitor container status
8. **Version tags** - don't use `latest` in production

## 📚 Additional Resources

- [Docker Documentation](https://docs.docker.com/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [Gmail API Documentation](https://developers.google.com/gmail/api)
- [PostgreSQL Docker Hub](https://hub.docker.com/_/postgres)

## 🆘 Support

For issues, see the main README.md or:
- Check logs: `docker-compose logs`
- Review troubleshooting section above
- Verify credentials and environment variables
