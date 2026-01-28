# Use Python 3.11 slim image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install PostgreSQL client for healthcheck and debugging
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    postgresql-client \
    cron \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better layer caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY *.py .
COPY sql/ ./sql/
COPY scripts/ ./scripts/
COPY .env.example .

# Create directories for credentials and logs
RUN mkdir -p /app/credentials /app/logs

# Copy entrypoint script
COPY docker-entrypoint.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

# Copy cron job file
COPY gmail-stats-cron /etc/cron.d/gmail-stats-cron
RUN chmod 0644 /etc/cron.d/gmail-stats-cron && \
    crontab /etc/cron.d/gmail-stats-cron

# Create cron log file
RUN touch /var/log/cron.log

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV TZ=UTC

# Volume for credentials and data persistence
VOLUME ["/app/credentials", "/app/logs"]

# Run entrypoint script
ENTRYPOINT ["docker-entrypoint.sh"]

# Default command - run cron in foreground
CMD ["cron", "-f"]
