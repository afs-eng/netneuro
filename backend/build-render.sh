#!/usr/bin/env bash
set -euo pipefail

# Executado pelo Render com Root Directory = backend, somente após aprovação do deploy.
uv sync --locked --no-dev
uv run --no-sync python manage.py check --deploy
uv run --no-sync python manage.py collectstatic --noinput

# Free não tem preDeployCommand. Migrações são parte deste build manual de homologação.
# Revisar migrações antes de cada deploy; não usar este fluxo para mudanças destrutivas.
uv run --no-sync python manage.py migrate --noinput
