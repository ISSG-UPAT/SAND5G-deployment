-include .env
export

TOOL_NAME ?= $(notdir $(CURDIR))
BACKUP_ROOT ?= ../../../.backups/deploy/tools/$(TOOL_NAME)
BACKUP_FILE ?= $(BACKUP_ROOT)/backup_$$(date +%F).zip
BACKUP_PATHS ?= volumes

build-socks5:
	docker build -f Dockerfile.socks5 -t sand5g-socks5:latest .

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f

backup:
	@mkdir -p "$(BACKUP_ROOT)"
	@if [ -d volumes ]; then \
		rm -f "$(BACKUP_FILE)"; \
		zip -r "$(BACKUP_FILE)" $(BACKUP_PATHS); \
	else \
		echo "No volumes directory found for $(TOOL_NAME); nothing to back up."; \
	fi

status:
	docker compose exec netbird netbird status

restart:
	docker compose restart netbird

# SSO login: the container's netbird up process prints the browser URL in its logs.
# Run this, find the "Please open the following URL" line, and open it in your browser.
login:
	docker compose logs -f netbird

help:
	@echo "Makefile for NetBird peer client"
	@echo ""
	@echo "Targets:"
	@echo "  up        Start the NetBird peer container"
	@echo "  down      Stop and remove the container"
	@echo "  logs      Follow container logs"
	@echo "  backup    Backup local volumes to .backups/deploy/tools/netbird"
	@echo "  status    Show NetBird peer connection status"
	@echo "  restart   Restart the peer container"
	@echo "  build-socks5  Build the microsocks SOCKS5 proxy image (required before first up)"
	@echo "  login         Tail logs to find the SSO browser URL (printed by netbird up)"
	@echo ""
	@echo "Variables (from .env):"
	@echo "  NB_SETUP_KEY        Setup key (optional — omit to use SSO browser login instead)"
	@echo "  NB_MANAGEMENT_URL   URL of the self-hosted management server"
	@echo "  NB_HOSTNAME         Peer hostname in the NetBird network (default: sand5g-peer)"
	@echo "  NB_LOG_LEVEL        Log level (default: info)"

all: help
.PHONY: all build-socks5 up down logs backup status restart login help
