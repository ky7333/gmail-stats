#!/bin/bash
set -e

echo "======================================"
echo "Gmail Stats - Container Starting"
echo "======================================"

# Check if .env exists, if not create from example
if [ ! -f /app/.env ]; then
    if [ -f /app/.env.example ]; then
        echo "Creating .env from .env.example..."
        cp /app/.env.example /app/.env
    fi
fi

# Load environment variables
if [ -f /app/.env ]; then
    export $(grep -v '^#' /app/.env | xargs)
fi

# Check for credentials.json
if [ ! -f /app/credentials/credentials.json ]; then
    echo "WARNING: credentials.json not found in /app/credentials/"
    echo "Please mount your credentials.json file to /app/credentials/"
    echo ""
    echo "Example:"
    echo "  docker run -v /path/to/credentials.json:/app/credentials/credentials.json ..."
else
    echo "✓ Found credentials.json"
    # Link credentials to app directory
    ln -sf /app/credentials/credentials.json /app/credentials.json
fi

# Check for token.json (OAuth token)
if [ -f /app/credentials/token.json ]; then
    echo "✓ Found existing OAuth token"
    ln -sf /app/credentials/token.json /app/token.json
else
    echo "ℹ OAuth token not found - will be created on first run"
fi

# Wait for database to be ready
echo ""
echo "Waiting for database to be ready..."
max_attempts=30
attempt=0

while [ $attempt -lt $max_attempts ]; do
    if PGPASSWORD=$DB_PASSWORD psql -h "$DB_HOST" -U "$DB_USER" -d "$DB_NAME" -c "SELECT 1" > /dev/null 2>&1; then
        echo "✓ Database connection successful"
        break
    fi
    attempt=$((attempt + 1))
    echo "  Attempt $attempt/$max_attempts - waiting for database..."
    sleep 2
done

if [ $attempt -eq $max_attempts ]; then
    echo "✗ Database connection failed after $max_attempts attempts"
    echo "Please check your database configuration in .env"
    exit 1
fi

# Run initial scrape if requested
if [ "$RUN_ON_STARTUP" = "true" ] || [ "$1" = "scrape-now" ]; then
    echo ""
    echo "======================================"
    echo "Running initial scrape..."
    echo "======================================"
    python main.py scrape 2>&1 | tee -a /app/logs/scrape.log
fi

echo ""
echo "======================================"
echo "Setup Complete"
echo "======================================"
echo "Cron schedule: $CRON_SCHEDULE (default: daily at 2 AM)"
echo "Logs: /app/logs/"
echo ""

# Execute the main command
exec "$@"
