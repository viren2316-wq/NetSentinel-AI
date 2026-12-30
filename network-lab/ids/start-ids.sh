#!/bin/sh

set -eu

iface=$(ip route | awk '
$1 == "10.77.10.0/24" {
    for (i = 1; i < NF; i++) {
        if ($i == "dev") {
            print $(i+1)
            exit
        }
    }
}')

if [ -z "$iface" ]; then
    echo "Client network interface not found" >&2
    exit 1
fi

echo "NetSentinel IDS monitoring interface: $iface"

exec suricata \
    -c /etc/suricata/netsentinel.yaml \
    --pcap="$iface" \
    --runmode single