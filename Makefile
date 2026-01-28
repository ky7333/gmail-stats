# Gmail Stats - Makefile for Docker operations

.PHONY: help build up down logs shell db scrape stats analyze clean backup

help: ## Show this help message
	@echo "Gmail Stats - Docker Commands"
	@echo ""
	@echo "Usage: make [target]"
	@echo ""
	@echo "Targets:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-15s %s\n", $$1, $$2}'

build: ## Build Docker images
	docker-compose build

up: ## Start containers in background
	docker-compose up -d

down: ## Stop and remove containers
	docker-compose down

logs: ## View logs (tail -f)
	docker-compose logs -f

logs-scrape: ## View scrape logs
	tail -f logs/scrape.log

shell: ## Open bash shell in scraper container
	docker-compose exec gmail-scraper bash

db: ## Open PostgreSQL shell
	docker-compose exec postgres psql -U postgres -d gmail_stats

scrape: ## Run manual scrape
	docker-compose exec gmail-scraper python main.py scrape

scrape-inbox: ## Scrape inbox only
	docker-compose exec gmail-scraper python main.py scrape 'in:inbox'

stats: ## Show email statistics
	docker-compose exec gmail-scraper python main.py stats

analyze: ## Run analysis and generate CSV reports
	docker-compose exec gmail-scraper python analyze.py

migrate: ## Run database migration
	docker-compose exec gmail-scraper python scripts/migrate_db.py

restart: ## Restart containers
	docker-compose restart

rebuild: down build up ## Rebuild and restart everything

status: ## Show container status
	docker-compose ps

clean: ## Remove containers, volumes, and images
	docker-compose down -v
	docker rmi gmail-stats:latest 2>/dev/null || true

backup-db: ## Backup database to file
	@mkdir -p backups
	docker-compose exec -T postgres pg_dump -U postgres gmail_stats | gzip > backups/backup-$$(date +%Y%m%d-%H%M%S).sql.gz
	@echo "Backup created in backups/"

restore-db: ## Restore database from latest backup (use FILE=path to specify)
	@if [ -z "$(FILE)" ]; then \
		FILE=$$(ls -t backups/*.sql.gz | head -1); \
		echo "Restoring from $$FILE"; \
		gunzip -c $$FILE | docker-compose exec -T postgres psql -U postgres gmail_stats; \
	else \
		gunzip -c $(FILE) | docker-compose exec -T postgres psql -U postgres gmail_stats; \
	fi

setup: ## Initial setup - create directories
	mkdir -p credentials logs backups
	@echo "✓ Created directories"
	@echo ""
	@echo "Next steps:"
	@echo "1. Copy credentials.json to credentials/"
	@echo "2. Edit docker-compose.yml with your DB_PASSWORD"
	@echo "3. Run: make up"

test-db: ## Test database connection
	docker-compose exec gmail-scraper sh -c 'PGPASSWORD=$$DB_PASSWORD psql -h $$DB_HOST -U $$DB_USER -d $$DB_NAME -c "SELECT COUNT(*) FROM emails;"'

watch-logs: ## Watch scrape logs in real-time
	watch -n 5 'tail -30 logs/scrape.log'

.DEFAULT_GOAL := help
