.PHONY: help setup install dev test lint format clean docs build

# Variables
PYTHON := python
POETRY := poetry
VENV := .venv
BIN := $(VENV)/bin
APP_NAME := account-service
SRC := src
TESTS := tests

# Colors for output
BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[0;33m
RED := \033[0;31m
NC := \033[0m # No Color

help: ## Show this help message
	@echo "$(BLUE)╔════════════════════════════════════════════════════════════╗$(NC)"
	@echo "$(BLUE)║  $(APP_NAME) - Available Commands                   ║$(NC)"
	@echo "$(BLUE)╚════════════════════════════════════════════════════════════╝$(NC)"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "$(GREEN)%-20s$(NC) %s\n", $$1, $$2}'
	@echo ""

# ============================================================================
# Setup & Installation
# ============================================================================

setup: ## Setup project with Poetry (install + create venv)
	@echo "$(BLUE)Setting up $(APP_NAME) with Poetry...$(NC)"
	$(POETRY) install
	@echo "$(GREEN)✓ Setup complete! Run 'make dev' to start.$(NC)"

install: ## Install dependencies using pip
	@echo "$(BLUE)Installing dependencies with pip...$(NC)"
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -r requirements.txt
	@echo "$(GREEN)✓ Installation complete!$(NC)"

install-dev: ## Install dependencies including dev tools
	@echo "$(BLUE)Installing dependencies with dev tools...$(NC)"
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -r requirements.txt
	$(PYTHON) -m pip install pytest pytest-asyncio pytest-cov black flake8 isort mypy pylint bandit
	@echo "$(GREEN)✓ Dev installation complete!$(NC)"

venv: ## Create Python virtual environment
	@echo "$(BLUE)Creating virtual environment...$(NC)"
	$(PYTHON) -m venv $(VENV)
	@echo "$(GREEN)✓ Virtual environment created at $(VENV)$(NC)"
	@echo "$(YELLOW)Activate with: source $(VENV)/bin/activate$(NC)"

# ============================================================================
# Development & Running
# ============================================================================

dev: ## Start development server (auto-reload on code changes)
	@echo "$(BLUE)Starting $(APP_NAME) development server...$(NC)"
	@echo "$(YELLOW)Server will be available at: http://localhost:8000$(NC)"
	@echo "$(YELLOW)Swagger docs at: http://localhost:8000/docs$(NC)"
	$(POETRY) run uvicorn $(SRC).main:app --reload --host 0.0.0.0 --port 8000

dev-pip: ## Start development server (using pip, no Poetry)
	@echo "$(BLUE)Starting $(APP_NAME) development server (pip)...$(NC)"
	@echo "$(YELLOW)Server will be available at: http://localhost:8000$(NC)"
	python -m uvicorn $(SRC).main:app --reload --host 0.0.0.0 --port 8000

dev-port: ## Start dev server on custom port (usage: make dev-port PORT=8001)
	@echo "$(BLUE)Starting $(APP_NAME) on port $(PORT)...$(NC)"
	$(POETRY) run uvicorn $(SRC).main:app --reload --host 0.0.0.0 --port $(PORT)

# ============================================================================
# Testing
# ============================================================================

test: ## Run all unit tests
	@echo "$(BLUE)Running unit tests...$(NC)"
	$(POETRY) run pytest $(TESTS)/unit/ -v

test-quick: ## Run tests without verbose output
	@echo "$(BLUE)Running tests (quick mode)...$(NC)"
	$(POETRY) run pytest $(TESTS)/unit/ -q

test-specific: ## Run specific test (usage: make test-specific FILE=test_file.py)
	@echo "$(BLUE)Running specific test: $(FILE)$(NC)"
	$(POETRY) run pytest $(TESTS)/unit/$(FILE) -v

test-coverage: ## Run tests with coverage report
	@echo "$(BLUE)Running tests with coverage...$(NC)"
	$(POETRY) run pytest $(TESTS)/unit/ --cov=$(SRC) --cov-report=html --cov-report=term
	@echo "$(GREEN)✓ Coverage report generated: htmlcov/index.html$(NC)"

test-watch: ## Run tests in watch mode (re-run on file changes)
	@echo "$(BLUE)Running tests in watch mode...$(NC)"
	$(POETRY) run pytest-watch $(TESTS)/unit/ -v

# ============================================================================
# Code Quality
# ============================================================================

format: ## Format code with Black and isort
	@echo "$(BLUE)Formatting code...$(NC)"
	$(POETRY) run black $(SRC)/ $(TESTS)/
	$(POETRY) run isort $(SRC)/ $(TESTS)/
	@echo "$(GREEN)✓ Code formatted!$(NC)"

lint: ## Run all linters (flake8, pylint, mypy)
	@echo "$(BLUE)Running linters...$(NC)"
	@echo "$(YELLOW)→ flake8$(NC)"
	$(POETRY) run flake8 $(SRC)/ --max-line-length=100
	@echo "$(YELLOW)→ pylint$(NC)"
	$(POETRY) run pylint $(SRC)/ --disable=all --enable=E,F || true
	@echo "$(YELLOW)→ mypy$(NC)"
	$(POETRY) run mypy $(SRC)/ || true
	@echo "$(GREEN)✓ Linting complete!$(NC)"

lint-flake8: ## Run flake8 linter only
	@echo "$(BLUE)Running flake8...$(NC)"
	$(POETRY) run flake8 $(SRC)/ --max-line-length=100

lint-pylint: ## Run pylint only
	@echo "$(BLUE)Running pylint...$(NC)"
	$(POETRY) run pylint $(SRC)/ || true

lint-mypy: ## Run mypy type checker only
	@echo "$(BLUE)Running mypy...$(NC)"
	$(POETRY) run mypy $(SRC)/ || true

security: ## Run security check with bandit
	@echo "$(BLUE)Running security checks...$(NC)"
	$(POETRY) run bandit -r $(SRC)/ -f json -o bandit-report.json || true
	@echo "$(GREEN)✓ Security check complete! (bandit-report.json)$(NC)"

quality: ## Run all quality checks (format, lint, security)
	@echo "$(BLUE)Running all quality checks...$(NC)"
	$(MAKE) format
	$(MAKE) lint
	$(MAKE) security
	@echo "$(GREEN)✓ All quality checks complete!$(NC)"

# ============================================================================
# API Testing
# ============================================================================

api-test: ## Run API tests with bash script
	@echo "$(BLUE)Running API tests...$(NC)"
	bash test_api.sh

api-health: ## Quick health check
	@echo "$(BLUE)Checking API health...$(NC)"
	curl -s http://localhost:8000/health | jq .

api-providers: ## Get supported providers
	@echo "$(BLUE)Getting supported providers...$(NC)"
	curl -s http://localhost:8000/api/v1/onboarding/providers/supported | jq .

# ============================================================================
# Documentation
# ============================================================================

docs: ## Open Swagger documentation in browser
	@echo "$(BLUE)Opening Swagger documentation...$(NC)"
	@echo "$(YELLOW)Make sure server is running: make dev$(NC)"
	@echo "$(YELLOW)Opening: http://localhost:8000/docs$(NC)"
	@command -v open >/dev/null 2>&1 && open http://localhost:8000/docs || \
	command -v xdg-open >/dev/null 2>&1 && xdg-open http://localhost:8000/docs || \
	echo "Please open http://localhost:8000/docs in your browser"

redoc: ## Open ReDoc documentation
	@echo "$(BLUE)Opening ReDoc documentation...$(NC)"
	@echo "$(YELLOW)Make sure server is running: make dev$(NC)"
	@command -v open >/dev/null 2>&1 && open http://localhost:8000/redoc || \
	command -v xdg-open >/dev/null 2>&1 && xdg-open http://localhost:8000/redoc || \
	echo "Please open http://localhost:8000/redoc in your browser"

# ============================================================================
# Dependency Management
# ============================================================================

deps: ## Show all installed dependencies
	@echo "$(BLUE)Installed dependencies:$(NC)"
	$(POETRY) show

deps-tree: ## Show dependency tree
	@echo "$(BLUE)Dependency tree:$(NC)"
	$(POETRY) show --tree

deps-outdated: ## Show outdated dependencies
	@echo "$(BLUE)Outdated dependencies:$(NC)"
	$(POETRY) outdated

update-deps: ## Update all dependencies to latest versions
	@echo "$(BLUE)Updating dependencies...$(NC)"
	$(POETRY) update
	@echo "$(GREEN)✓ Dependencies updated!$(NC)"

# ============================================================================
# Database
# ============================================================================

db-migrate: ## Run database migrations (placeholder)
	@echo "$(YELLOW)Database migrations not yet implemented.$(NC)"
	@echo "$(YELLOW)When migrations are ready, add alembic commands here.$(NC)"

# ============================================================================
# Cleanup
# ============================================================================

clean: ## Clean up generated files and caches
	@echo "$(BLUE)Cleaning up...$(NC)"
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .mypy_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name htmlcov -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name .coverage -delete 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type f -name "*.pyo" -delete 2>/dev/null || true
	rm -f bandit-report.json 2>/dev/null || true
	@echo "$(GREEN)✓ Cleanup complete!$(NC)"

clean-all: ## Clean everything including virtual environment
	@echo "$(BLUE)Cleaning everything...$(NC)"
	$(MAKE) clean
	rm -rf $(VENV) 2>/dev/null || true
	rm -rf dist/ build/ *.egg-info/ 2>/dev/null || true
	@echo "$(GREEN)✓ Full cleanup complete!$(NC)"

# ============================================================================
# Build & Release
# ============================================================================

build: ## Build package for distribution
	@echo "$(BLUE)Building package...$(NC)"
	$(POETRY) build
	@echo "$(GREEN)✓ Package built!$(NC)"

version: ## Show project version
	@echo "$(BLUE)Project version:$(NC)"
	$(POETRY) version

# ============================================================================
# Utilities
# ============================================================================

info: ## Show project information
	@echo "$(BLUE)╔════════════════════════════════════════════════════════════╗$(NC)"
	@echo "$(BLUE)║  Project Information                                       ║$(NC)"
	@echo "$(BLUE)╚════════════════════════════════════════════════════════════╝$(NC)"
	@echo ""
	@echo "$(GREEN)Project:$(NC) $(APP_NAME)"
	@echo "$(GREEN)Python:$(NC) $(shell $(PYTHON) --version)"
	@echo "$(GREEN)Poetry:$(NC) $(shell $(POETRY) --version 2>/dev/null || echo 'Not installed')"
	@echo "$(GREEN)Source:$(NC) $(SRC)/"
	@echo "$(GREEN)Tests:$(NC) $(TESTS)/"
	@echo ""
	@echo "$(YELLOW)Quick start:$(NC)"
	@echo "  1. make setup         # Install dependencies"
	@echo "  2. make test          # Run tests"
	@echo "  3. make dev           # Start dev server"
	@echo ""

check: ## Quick project health check
	@echo "$(BLUE)Running health check...$(NC)"
	@echo "$(YELLOW)→ Python version$(NC)"
	@$(PYTHON) --version
	@echo "$(YELLOW)→ Poetry installed$(NC)"
	@$(POETRY) --version 2>/dev/null && echo "$(GREEN)✓ Poetry ready$(NC)" || echo "$(RED)✗ Poetry not found$(NC)"
	@echo "$(YELLOW)→ Running tests$(NC)"
	@$(MAKE) test-quick
	@echo "$(GREEN)✓ Health check complete!$(NC)"

# ============================================================================
# Docker Compose (Development)
# ============================================================================

docker-env: ## Create .env file from .env.docker
	@echo "$(BLUE)Creating .env from .env.docker...$(NC)"
	cp .env.docker .env
	@echo "$(GREEN)✓ .env created$(NC)"

docker-up: docker-env ## Start all services (PostgreSQL, Redis, Account Service)
	@echo "$(BLUE)Starting services...$(NC)"
	docker-compose up -d
	@echo "$(GREEN)✓ Services started!$(NC)"
	@echo "$(YELLOW)Account Service: http://localhost:8001$(NC)"
	@echo "$(YELLOW)API Docs: http://localhost:8001/docs$(NC)"
	@echo "$(YELLOW)pgAdmin: http://localhost:5050 (admin@example.com / admin)$(NC)"

docker-down: ## Stop all services
	@echo "$(BLUE)Stopping services...$(NC)"
	docker-compose down
	@echo "$(GREEN)✓ Services stopped$(NC)"

docker-logs: ## View logs from all services
	docker-compose logs -f

docker-logs-app: ## View account-service logs
	docker-compose logs -f account-service

docker-logs-db: ## View PostgreSQL logs
	docker-compose logs -f postgres

docker-build: ## Build Docker image
	@echo "$(BLUE)Building Docker image...$(NC)"
	docker-compose build --no-cache account-service
	@echo "$(GREEN)✓ Docker image built!$(NC)"

docker-ps: ## Show running containers
	docker-compose ps

docker-shell: ## Open bash shell in app container
	docker-compose exec account-service /bin/bash

docker-test: ## Run tests in Docker
	@echo "$(BLUE)Running tests in Docker...$(NC)"
	docker-compose run account-service pytest tests/unit/ -v

docker-test-cov: ## Run tests with coverage in Docker
	@echo "$(BLUE)Running tests with coverage...$(NC)"
	docker-compose run account-service pytest tests/unit/ --cov=app --cov-report=html
	@echo "$(GREEN)✓ Coverage report generated in htmlcov/index.html$(NC)"

docker-db: ## Connect to PostgreSQL database
	docker-compose exec postgres psql -U cloud_user -d cloud_db

docker-db-backup: ## Backup database to backups/ directory
	@mkdir -p backups
	docker-compose exec postgres pg_dump -U cloud_user -d cloud_db > backups/backup_$(shell date +%Y%m%d_%H%M%S).sql
	@echo "$(GREEN)✓ Database backed up$(NC)"

docker-db-restore: ## Restore database (usage: make docker-db-restore FILE=backup.sql)
	@if [ -z "$(FILE)" ]; then echo "Usage: make docker-db-restore FILE=backup.sql"; exit 1; fi
	docker-compose exec -T postgres psql -U cloud_user -d cloud_db < $(FILE)
	@echo "$(GREEN)✓ Database restored$(NC)"

docker-clean: ## Clean up containers and volumes
	@echo "$(BLUE)Removing containers and volumes...$(NC)"
	docker-compose down -v
	@echo "$(GREEN)✓ Cleaned up$(NC)"

docker-pgadmin: ## Start with pgAdmin for database management
	docker-compose --profile dev up -d
	@echo "$(GREEN)✓ pgAdmin available at http://localhost:5050$(NC)"

# ============================================================================
# Complete Workflows
# ============================================================================

setup-dev: ## Complete setup for development (setup + test + quality)
	@echo "$(BLUE)Setting up development environment...$(NC)"
	$(MAKE) setup
	$(MAKE) test-quick
	$(MAKE) quality
	@echo "$(GREEN)✓ Development environment ready!$(NC)"
	@echo "$(YELLOW)Start coding with: make dev$(NC)"

ci: ## Run CI checks (lint + test + coverage)
	@echo "$(BLUE)Running CI checks...$(NC)"
	$(MAKE) lint
	$(MAKE) test-coverage
	@echo "$(GREEN)✓ CI checks passed!$(NC)"

pre-commit: ## Run pre-commit checks (format + lint + test)
	@echo "$(BLUE)Running pre-commit checks...$(NC)"
	$(MAKE) format
	$(MAKE) lint
	$(MAKE) test-quick
	@echo "$(GREEN)✓ Pre-commit checks passed!$(NC)"

# ============================================================================
# Default Target
# ============================================================================

.DEFAULT_GOAL := help
