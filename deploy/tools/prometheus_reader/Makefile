
# Default tag (can be overridden on the command line)
IMAGE_NAME ?= prometheus-reader:latest
DOCKERFILE ?= src/Dockerfile
PYTHON ?= python
TOOL_NAME ?= $(notdir $(CURDIR))
BACKUP_ROOT ?= ../../../.backups/deploy/tools/$(TOOL_NAME)
BACKUP_FILE ?= $(BACKUP_ROOT)/backup_$$(date +%F).zip
BACKUP_PATHS ?= volumes


# New image for testing script changes
MODIFIED_IMAGE_NAME ?= prometheus-reader-modified
SCRIPT_DOCKERFILE ?= src/Dockerfile-modified


# Local build with custom SNORT3_TAG
build:
	docker build \
		-t $(IMAGE_NAME) \
		-f $(DOCKERFILE) ./src


# Build new image based on the previous one with updated scripts
rebuild:
	docker build \
		--build-arg BASE_IMAGE=$(IMAGE_NAME) \
		-t $(MODIFIED_IMAGE_NAME) \
		-f $(SCRIPT_DOCKERFILE) ./src

backup:
	@mkdir -p "$(BACKUP_ROOT)"
	@if [ -d volumes ]; then \
		rm -f "$(BACKUP_FILE)"; \
		zip -r "$(BACKUP_FILE)" $(BACKUP_PATHS); \
	else \
		echo "No volumes directory found for $(TOOL_NAME); nothing to back up."; \
	fi

lint:
	$(PYTHON) -m compileall src/app

help:
	@echo "Makefile for Prometheus Reader"
	@echo ""
	@echo "Usage:"
	@echo "  make build    Build the Prometheus Reader image"
	@echo "  make rebuild  Build the modified test image"
	@echo "  make lint     Compile-check the Python source"
	@echo "  make backup   Backup local volumes to .backups/deploy/tools/prometheus_reader"
	@echo "  make all      Show this help"
	@echo ""
	@echo "Available variables:"
	@echo "  IMAGE_NAME                 Name of the base image (default: $(IMAGE_NAME))"
	@echo "  MODIFIED_IMAGE_NAME        Name of the modified image (default: $(MODIFIED_IMAGE_NAME))"

all: help
.PHONY: all build rebuild backup lint
