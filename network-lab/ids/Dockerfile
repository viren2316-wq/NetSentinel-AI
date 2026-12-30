FROM alpine:3.22

RUN apk add --no-cache suricata

COPY suricata.yaml /etc/suricata/netsentinel.yaml
COPY netsentinel.rules /etc/suricata/rules/netsentinel.rules
COPY start-ids.sh /usr/local/bin/start-ids.sh

RUN chmod +x /usr/local/bin/start-ids.sh

ENTRYPOINT ["/usr/local/bin/start-ids.sh"]