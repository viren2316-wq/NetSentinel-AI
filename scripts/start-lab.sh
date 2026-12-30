#!/usr/bin/env bash

set -euo pipefail
umask 077

cd "$(dirname "$0")/.."

echo "===== NETSENTINEL-AI STARTUP ====="

if pgrep -f '[b]ackend.collectors|[u]vicorn.*backend.api.dashboard|[s]nmptrapd.*snmp-traps.local' >/dev/null; then
    echo "Existing monitoring services detected."
    echo "Stop existing collectors and FastAPI before launching."
    exit 1
fi

for file in \
    .env \
    .venv/bin/python \
    config/snmpd.local.conf \
    config/snmp-traps.local/receiver/snmptrapd.conf \
    frontend/dist/index.html
do
    if [ ! -f "$file" ]; then
        echo "Missing required file: $file"
        exit 1
    fi
done

sudo -v

if ! sudo -n docker info >/dev/null 2>&1; then
    sudo service docker start
fi

sudo -n docker compose up -d

sudo bash scripts/lab-routing.sh

echo "Waiting for PostgreSQL..."

for attempt in $(seq 1 30); do
    if sudo -n docker exec ns-database \
        pg_isready -U netsentinel -d netsentinel \
        >/dev/null 2>&1
    then
        break
    fi

    sleep 2
done

sudo -n docker exec ns-database \
    pg_isready -U netsentinel -d netsentinel

exec .venv/bin/python -u scripts/run_services.py