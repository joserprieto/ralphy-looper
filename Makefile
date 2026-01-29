# ==================================================================================== #
# PROJECT: Ralph Orchestrator
# DESCRIPTION: AI coding assistant loop orchestrator - wrapper entry point
# ==================================================================================== #

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Core Configuration
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SHELL := /bin/bash
.DEFAULT_GOAL := help

# Project metadata
PROJECT_NAME := Ralph Orchestrator
VERSION := 0.3.0

# Tool configuration
POETRY ?= poetry
PYTHON ?= python3
PYTHON_MIN_VERSION := 3.11

# CLI arguments
ARGS ?=

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Colors and Formatting
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

ifneq ($(TERM),)
    RED := $(shell tput setaf 1)
    GREEN := $(shell tput setaf 2)
    YELLOW := $(shell tput setaf 3)
    BLUE := $(shell tput setaf 4)
    CYAN := $(shell tput setaf 6)
    BOLD := $(shell tput bold)
    DIM := $(shell tput dim)
    RESET := $(shell tput sgr0)
else
    RED :=
    GREEN :=
    YELLOW :=
    BLUE :=
    CYAN :=
    BOLD :=
    DIM :=
    RESET :=
endif

# Icons
CHECK := ✓
CROSS := ✗
INFO := ℹ
WARN := ⚠

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Helper Functions
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

define print_header
	@echo ""
	@echo "$(BOLD)$(BLUE)━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$(RESET)"
	@echo "$(BOLD)$(BLUE)  $(1)$(RESET)"
	@echo "$(BOLD)$(BLUE)━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$(RESET)"
	@echo ""
endef

define print_success
	@echo "$(GREEN)$(CHECK)$(RESET) $(1)"
endef

define print_error
	@echo "$(RED)$(CROSS)$(RESET) $(1)"
endef

define print_warning
	@echo "$(YELLOW)$(WARN)$(RESET) $(1)"
endef

define print_info
	@echo "$(CYAN)$(INFO)$(RESET) $(1)"
endef

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Dependency Checks (Makefile dependencies only)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

.PHONY: check/deps
check/deps: ## Check Makefile dependencies (python, poetry)
	$(call print_header,Checking Makefile Dependencies)
	@MISSING=0; \
	\
	echo "$(BOLD)Required:$(RESET)"; \
	echo ""; \
	if command -v $(PYTHON) >/dev/null 2>&1; then \
		PY_VERSION=$$($(PYTHON) --version | awk '{print $$2}'); \
		PY_MAJOR=$$(echo $$PY_VERSION | cut -d. -f1); \
		PY_MINOR=$$(echo $$PY_VERSION | cut -d. -f2); \
		if [ $$PY_MAJOR -ge 3 ] && [ $$PY_MINOR -ge 11 ]; then \
			echo "$(GREEN)$(CHECK)$(RESET) python3 ($$PY_VERSION)"; \
		else \
			echo "$(RED)$(CROSS)$(RESET) python3 $$PY_VERSION < $(PYTHON_MIN_VERSION)"; \
			MISSING=$$((MISSING + 1)); \
		fi; \
	else \
		echo "$(RED)$(CROSS)$(RESET) python3 not found"; \
		MISSING=$$((MISSING + 1)); \
	fi; \
	\
	if command -v $(POETRY) >/dev/null 2>&1; then \
		POETRY_VER=$$($(POETRY) --version 2>/dev/null | awk '{print $$3}' | tr -d '()'); \
		echo "$(GREEN)$(CHECK)$(RESET) poetry ($$POETRY_VER)"; \
	else \
		echo "$(RED)$(CROSS)$(RESET) poetry not found"; \
		echo "  $(YELLOW)→$(RESET) Install: pip install poetry"; \
		MISSING=$$((MISSING + 1)); \
	fi; \
	\
	echo ""; \
	if [ $$MISSING -eq 0 ]; then \
		echo "$(GREEN)$(CHECK)$(RESET) All Makefile dependencies satisfied"; \
	else \
		echo "$(RED)$(CROSS)$(RESET) $$MISSING dependencies missing"; \
		exit 1; \
	fi

.PHONY: check/venv
check/venv: ## Check if virtual environment exists
	@if [ ! -d ".venv" ] && ! $(POETRY) env info --path >/dev/null 2>&1; then \
		echo "$(YELLOW)$(WARN)$(RESET) Virtual environment not found"; \
		echo "  $(CYAN)→$(RESET) Run 'make install' first"; \
		exit 1; \
	fi

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Installation
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

.PHONY: install
install: check/deps ## Install project dependencies
	$(call print_header,Installing Dependencies)
	@$(POETRY) install
	$(call print_success,Dependencies installed)
	@echo ""
	$(call print_info,Run 'make run ARGS="--help"' to see ralph options)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Running
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

.PHONY: run
run: check/venv ## Run ralph CLI (use ARGS="..." for arguments)
	@$(POETRY) run ralph $(ARGS)

.PHONY: run/init
run/init: check/venv ## Initialize a new project (use ARGS="project-name")
	@$(POETRY) run ralph init $(ARGS)

.PHONY: run/version
run/version: check/venv ## Show ralph version
	@$(POETRY) run ralph version

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Testing
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

.PHONY: test
test: check/venv ## Run all tests
	$(call print_header,Running Tests)
	@$(POETRY) run pytest
	$(call print_success,Tests passed)

.PHONY: test/unit
test/unit: check/venv ## Run unit tests only
	$(call print_header,Running Unit Tests)
	@$(POETRY) run pytest tests/unit/ -v
	$(call print_success,Unit tests passed)

.PHONY: test/integration
test/integration: check/venv ## Run integration tests only
	$(call print_header,Running Integration Tests)
	@$(POETRY) run pytest tests/integration/ -v
	$(call print_success,Integration tests passed)

.PHONY: test/cov
test/cov: check/venv ## Run tests with coverage
	$(call print_header,Running Tests with Coverage)
	@$(POETRY) run pytest --cov=ralph --cov-report=term-missing

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Code Quality
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

.PHONY: lint
lint: check/venv ## Run linter (ruff)
	$(call print_header,Running Linter)
	@$(POETRY) run ruff check ralph/ tests/
	$(call print_success,Linting passed)

.PHONY: lint/fix
lint/fix: check/venv ## Fix lint issues automatically
	$(call print_header,Fixing Lint Issues)
	@$(POETRY) run ruff check --fix ralph/ tests/
	$(call print_success,Fixes applied)

.PHONY: format
format: check/venv ## Format code with ruff
	$(call print_header,Formatting Code)
	@$(POETRY) run ruff format ralph/ tests/
	$(call print_success,Code formatted)

.PHONY: typecheck
typecheck: check/venv ## Run type checker (mypy)
	$(call print_header,Running Type Checker)
	@$(POETRY) run mypy ralph/
	$(call print_success,Type check passed)

.PHONY: qa
qa: lint typecheck test ## Run all quality checks
	$(call print_success,All quality checks passed)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Cleanup
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

.PHONY: clean
clean: ## Clean temporary files
	$(call print_header,Cleaning Up)
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	@rm -rf .coverage htmlcov/ 2>/dev/null || true
	$(call print_success,Cleanup complete)

.PHONY: clean/all
clean/all: clean ## Clean everything including virtualenv
	$(call print_header,Deep Cleaning)
	@rm -rf .venv/ 2>/dev/null || true
	$(call print_success,Deep cleanup complete)
	$(call print_info,Run 'make install' to reinstall)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Help
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

.PHONY: help
help: ## Show this help message
	@echo "$(BOLD)$(BLUE)╔══════════════════════════════════════════════════════════════╗$(RESET)"
	@echo "$(BOLD)$(BLUE)║     $(PROJECT_NAME) v$(VERSION)                          ║$(RESET)"
	@echo "$(BOLD)$(BLUE)╚══════════════════════════════════════════════════════════════╝$(RESET)"
	@echo ""
	@echo "$(BOLD)Available Commands:$(RESET)"
	@echo ""
	@grep -E '^[a-zA-Z_/-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  $(CYAN)%-20s$(RESET) %s\n", $$1, $$2}'
	@echo ""
	@echo "$(BOLD)Quick Start:$(RESET)"
	@echo "  $(DIM)make check/deps$(RESET)              # Verify dependencies"
	@echo "  $(DIM)make install$(RESET)                 # Install project"
	@echo "  $(DIM)make run ARGS=\"run config.yaml\"$(RESET)  # Run orchestrator"
	@echo ""
	@echo "$(BOLD)Examples:$(RESET)"
	@echo "  $(DIM)make run/init ARGS=\"my-project\"$(RESET)  # Scaffold new project"
	@echo "  $(DIM)make test$(RESET)                         # Run tests"
	@echo "  $(DIM)make qa$(RESET)                           # Run all quality checks"
	@echo ""
