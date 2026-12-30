#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

if pgrep -f '[s]cripts/run_services.py' >/dev/null; then
    echo "Press Ctrl+C in the startup terminal first."
    exit 1
fi

if pgrep -f '[b]ackend.collectors|[u]vicorn.*backend.api.dashboard|[s]nmptrapd.*snmp-traps.local' >/dev/null; then
    echo "Monitoring services are still running."
    echo "Stop them before stopping Docker containers."
    exit 1
fi

sudo docker compose stop

echo "NetSentinel-AI containers stopped."
echo "PostgreSQL data preserved."