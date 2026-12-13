.PHONY: up down sync serve paths all
REPO := $(abspath ../..)
PY ?= python3

up: ; docker compose --env-file .env -f docker-compose.yml up -d
down: ; docker compose --env-file .env -f docker-compose.yml down
sync: ; $(PY) $(REPO)/scripts/hub_all.py --target $(T)
all: sync
serve: ; $(PY) $(REPO)/scripts/hub_graph_app.py --target $(T) --serve
paths: ; $(PY) $(REPO)/scripts/neo4j_paths.py --target $(T)
