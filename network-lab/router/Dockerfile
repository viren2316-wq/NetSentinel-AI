FROM alpine:3.22

RUN apk add --no-cache \
    iptables \
    tcpdump \
    net-snmp \
    net-snmp-tools

COPY firewall.sh /usr/local/bin/firewall.sh

RUN chmod +x /usr/local/bin/firewall.sh

ENTRYPOINT ["/usr/local/bin/firewall.sh"]