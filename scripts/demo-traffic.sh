#!/usr/bin/env bash

set -euo pipefail

DURATION="${1:-60}"

if [[ ! "$DURATION" =~ ^[1-9][0-9]{0,2}$ ]] ||
   (( DURATION > 120 )); then
    echo "Usage: $0 [duration: 1-120 seconds]"
    exit 1
fi

sudo -v

END_TIME=$((SECONDS + DURATION))

trap 'echo "Traffic generation stopped"; exit 0' INT TERM

echo "NetSentinel traffic generator started"
echo "Duration: $DURATION seconds"

while (( SECONDS < END_TIME )); do

    # Generate permitted HTTP traffic
    if sudo docker exec ns-client wget -T 2 -qO /dev/null \
        http://10.77.20.10:8080; then
        echo "[HTTP] Port 8080 reachable"
    fi

    # Generate ICMP traffic
    sudo docker exec ns-client ping -c 1 -W 1 \
        10.77.20.10 > /dev/null 2>&1 || true

    # Test a port restricted by the firewall
    if sudo docker exec ns-client wget -T 1 -qO /dev/null \
        http://10.77.20.10:8081; then
        echo "[WARNING] Port 8081 unexpectedly reachable"
    else
        echo "[TCP] Port 8081 no response"
    fi

    sleep 0.5

done

echo "Traffic generation completed"