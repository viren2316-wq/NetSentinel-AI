#!/bin/sh

set -eu

CLIENT="10.77.10.10"
SERVER="10.77.20.10"

iptables -w -P FORWARD DROP
iptables -w -F FORWARD

iptables -w -N NS_ALLOW 2>/dev/null || iptables -w -F NS_ALLOW
iptables -w -N NS_BLOCK 2>/dev/null || iptables -w -F NS_BLOCK

# Authorized traffic
iptables -w -A NS_ALLOW \
    -j NFLOG --nflog-group 10 --nflog-prefix NS_ALLOW

iptables -w -A NS_ALLOW -j ACCEPT

# Unauthorized traffic
iptables -w -A NS_BLOCK \
    -j NFLOG --nflog-group 11 --nflog-prefix NS_BLOCK

iptables -w -A NS_BLOCK -j DROP

# Stateful filtering
iptables -w -A FORWARD \
    -m conntrack --ctstate ESTABLISHED,RELATED \
    -j NS_ALLOW

iptables -w -A FORWARD \
    -s "$CLIENT" -d "$SERVER" \
    -p icmp --icmp-type echo-request \
    -j NS_ALLOW

iptables -w -A FORWARD \
    -s "$CLIENT" -d "$SERVER" \
    -p tcp --dport 8080 \
    -j NS_ALLOW

iptables -w -A FORWARD -j NS_BLOCK

echo "NetSentinel firewall initialized"

# Start the SNMP agent
# Restrict SNMP to the management host
iptables -w -C INPUT ! -s 10.77.30.1 -d 10.77.30.2 -p udp --dport 161 -j DROP 2>/dev/null || \
iptables -w -I INPUT 1 ! -s 10.77.30.1 -d 10.77.30.2 -p udp --dport 161 -j DROP

export SNMP_PERSISTENT_DIR=/var/lib/netsentinel-snmp
export SNMPCONFPATH=/etc/snmp:/var/lib/netsentinel-snmp

snmpd -f -Lo &

# Forward system logs to NetSentinel
syslogd -n -R 10.77.30.1:5514 &

echo "SNMP agent starting"

# Stream firewall packet summaries
capture() {
    group="$1"
    action="$2"

    tcpdump -i "nflog:$group" -nn -tt -l |
    while IFS= read -r line; do
        printf '%s %s\n' "$action" "$line"
    done
}

trap 'exit 0' TERM INT

capture 10 ALLOW &
capture 11 BLOCK &

wait