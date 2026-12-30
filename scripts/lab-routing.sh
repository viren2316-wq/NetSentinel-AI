#!/usr/bin/env bash

set -euo pipefail

CLIENT_NET="netsentinel_client_net"
SERVER_NET="netsentinel_server_net"

CLIENT_IP="10.77.10.10"
SERVER_IP="10.77.20.10"

MODE="${1:-apply}"

if [[ "$MODE" != "apply" && "$MODE" != "remove" ]]; then
    echo "Usage: $0 [apply|remove]"
    exit 1
fi

get_bridge() {
    local network_id
    network_id=$(docker network inspect \
        --format '{{.Id}}' "$1")

    echo "br-${network_id:0:12}"
}

CLIENT_BR=$(get_bridge "$CLIENT_NET")
SERVER_BR=$(get_bridge "$SERVER_NET")

ip link show "$CLIENT_BR" > /dev/null
ip link show "$SERVER_BR" > /dev/null

configure_rule() {
    local bridge="$1"
    local source="$2"
    local destination="$3"

    local rule=(
        -i "$bridge"
        -o "$bridge"
        -s "$source/32"
        -d "$destination/32"
        -m comment --comment "netsentinel-lab-routing"
        -j ACCEPT
    )

    if [[ "$MODE" == "apply" ]]; then
        if ! iptables -C DOCKER-USER "${rule[@]}" 2>/dev/null; then
            iptables -I DOCKER-USER 1 "${rule[@]}"
        fi
    else
        if iptables -C DOCKER-USER "${rule[@]}" 2>/dev/null; then
            iptables -D DOCKER-USER "${rule[@]}"
        fi
    fi
}

for bridge in "$CLIENT_BR" "$SERVER_BR"; do
    configure_rule "$bridge" "$CLIENT_IP" "$SERVER_IP"
    configure_rule "$bridge" "$SERVER_IP" "$CLIENT_IP"
done

echo "Client bridge: $CLIENT_BR"
echo "Server bridge: $SERVER_BR"
echo "Lab routing mode: $MODE"

iptables -L DOCKER-USER -n -v