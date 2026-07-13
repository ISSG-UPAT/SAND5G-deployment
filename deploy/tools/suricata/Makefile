
# Suricata image build helpers
IMAGE_TAG ?= 8.0.2
IMAGE_NAME ?= suricata-package
IMAGE_NAME_MODIFIED ?= suricata-package-modified
DOCKERFILE ?= src/Dockerfile
DOCKERFILE_MODIFIED ?= src/Dockerfile-modified
TOOL_NAME ?= $(notdir $(CURDIR))
BACKUP_ROOT ?= ../../../.backups/deploy/tools/$(TOOL_NAME)
BACKUP_FILE ?= $(BACKUP_ROOT)/backup_$$(date +%F).zip
BACKUP_PATHS ?= volumes


build:
	docker build \
		--build-arg SURICATA_VERSION=$(IMAGE_TAG) \
		-t $(IMAGE_NAME) \
		-f $(DOCKERFILE) .

build-modified:
	docker build \
		--build-arg BASE_IMAGE=$(IMAGE_NAME) \
		-t $(IMAGE_NAME_MODIFIED) \
		-f $(DOCKERFILE_MODIFIED) .

run:
	docker run -it --rm $(IMAGE_NAME_MODIFIED) /bin/bash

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

delete:
	docker rmi -f $(IMAGE_NAME)

delete-modified:
	docker rmi -f $(IMAGE_NAME_MODIFIED)

clean: delete-modified
	docker image prune -f

help:
	@echo "Makefile for Suricata Docker images"
	@echo ""
	@echo "Targets:"
	@echo "  build               Build the base Suricata image from source"
	@echo "  build-modified      Rebuild the image with updated scripts only"
	@echo "  run                 Interactive shell into the modified image"
	@echo "  up                  docker compose up -d"
	@echo "  down                docker compose down"
	@echo "  logs                docker compose logs -f"
	@echo "  backup              Backup local volumes to .backups/deploy/tools/suricata"
	@echo "  delete              Remove the base image"
	@echo "  delete-modified     Remove the modified image"
	@echo "  clean               Remove modified image + dangling layers"
	@echo ""
	@echo "Variables:"
	@echo "  IMAGE_TAG           Suricata version          (default: $(IMAGE_TAG))"
	@echo "  IMAGE_NAME          Base image name           (default: $(IMAGE_NAME))"
	@echo "  IMAGE_NAME_MODIFIED Modified image name       (default: $(IMAGE_NAME_MODIFIED))"

all: help
.PHONY: all build build-modified run up down logs backup delete delete-modified clean help
