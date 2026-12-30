# NetSentinel-AI Setup Guide

## 1. Prerequisites

The project was developed and tested on Kali Linux running under WSL2.

Required components:

- Docker Engine and Docker Compose
- Python and virtual environment support
- Node.js 24 and npm
- PostgreSQL client support through psycopg
- Net-SNMP command-line utilities and snmptrapd
- Ollama with the llama3.2:3b model
- Whisper.cpp for optional voice input

## 2. Python and Frontend Setup

From the project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Build the web interface:

```bash
cd frontend
npm ci
npm run build
cd ..
```

## 3. Database Credentials

Create a local environment file:

```bash
cp .env.example .env
chmod 600 .env
```

Configure the following variables:

```text
POSTGRES_USER=netsentinel
POSTGRES_DB=netsentinel
POSTGRES_PASSWORD=REPLACE_WITH_A_STRONG_PASSWORD
```

Never commit the populated .env file.

## 4. Private SNMPv3 Configuration

The deployment requires locally generated SNMPv3 credentials.

Create the required private directories:

```bash
mkdir -p \
  config/snmp-state.local \
  config/snmp-v3-client.local \
  config/snmp-traps.local/sender \
  config/snmp-traps.local/receiver \
  config/snmp-traps.local/state \
  reports/ids

chmod 700 config/snmp-state.local
chmod 700 config/snmp-v3-client.local
chmod 700 config/snmp-traps.local
```

Configure the following local files before launching the platform:

| File | Purpose |
| --- | --- |
| config/snmpd.local.conf | Router SNMP agent configuration |
| config/snmp-state.local/snmpd.conf | Persistent SNMP engine and USM user state |
| config/snmp-v3-client.local/snmp.conf | Monitoring client authentication |
| config/snmp-traps.local/sender/snmp.conf | Manual trap testing credentials |
| config/snmp-traps.local/receiver/snmptrapd.conf | Authorized trap receiver configuration |

The SNMP configuration must use:

| Setting | Value |
| --- | --- |
| Monitoring username | netsentinel_monitor |
| Trap username | netsentinel_trap |
| Security level | authPriv |
| Authentication algorithm | SHA-256 |
| Privacy algorithm | AES |
| Agent address | 10.77.30.2 |
| Agent port | UDP 161 |
| Trap receiver | 10.77.30.1 |
| Trap receiver port | UDP 9162 |

Generate separate authentication and privacy passphrases for each SNMPv3 user.

Register both users in the agent's persistent USM configuration. Grant read-only access to the monitoring user.

Configure the trap receiver using the router's actual SNMP engine ID. Configure the router's notification destination using the Net-SNMP trapsess directive.

The persistent engine ID must remain consistent with the authorized receiver configuration.

Private SNMP files and credentials must remain excluded from version control.

Net-SNMP reference:

https://www.net-snmp.org/docs/man/snmpd.conf.html

## 5. Initialize the Docker Lab

Start the Docker daemon if necessary:

```bash
sudo service docker start
```

Start the configured containers:

```bash
sudo docker compose up -d
sudo bash scripts/lab-routing.sh
```

Verify PostgreSQL connectivity:

```bash
sudo docker exec ns-database pg_isready \
  -U netsentinel \
  -d netsentinel
```

## 6. Initialize PostgreSQL Schemas

For a new database, apply the SQL files in dependency order:

```bash
for schema in \
  schema.sql \
  monitoring_schema.sql \
  icmp_schema.sql \
  ids_schema.sql \
  security_correlation.sql \
  security_incidents.sql \
  anomaly_detection.sql \
  notifications.sql \
  notify_anomalies.sql \
  remediation.sql \
  syslog_schema.sql \
  snmp_traps.sql \
  config_drift.sql
do
  sudo docker exec -i ns-database psql \
    -v ON_ERROR_STOP=1 \
    -U netsentinel \
    -d netsentinel \
    < "backend/database/$schema" || break
done
```

Review any initialization errors before continuing.

Do not delete an existing PostgreSQL volume to resolve schema errors.

## 7. Local AI Model

Start Ollama if it is not already running:

```bash
ollama serve
```

In another terminal:

```bash
ollama pull llama3.2:3b
ollama list
```

The application uses the local Ollama endpoint on port 11434.

## 8. Voice Recognition

The voice assistant uses Whisper.cpp and the lightweight Tiny English model.

Whisper.cpp project:

https://github.com/ggml-org/whisper.cpp

The installation used during development was located at:

```text
~/.local/share/netsentinel/whisper.cpp/
```

Expected executable and model paths:

```text
~/.local/share/netsentinel/whisper.cpp/build/bin/whisper-cli
~/.local/share/netsentinel/whisper.cpp/models/ggml-tiny.en.bin
```

Build Whisper.cpp and download the Tiny English model using its installation instructions.

Voice input requires browser microphone permission. The text-based assistant remains available without Whisper.cpp.

## 9. Start NetSentinel-AI

```bash
bash scripts/start-lab.sh
```

Access the dashboard:

http://127.0.0.1:8000

Service logs are stored locally in:

```text
reports/runtime/
```

## 10. Validate the Deployment

Check the backend:

```bash
curl http://127.0.0.1:8000/api/health
```

Test permitted traffic:

```bash
sudo docker exec ns-client wget -T 5 -qO- \
  http://10.77.20.10:8080
```

Test restricted traffic:

```bash
sudo docker exec ns-client wget -T 5 -qO- \
  http://10.77.20.10:8081
```

The permitted request should return the web server response. The restricted request should time out.

Check automated security tests:

```bash
source .venv/bin/activate
python -m unittest discover -s tests -v
```

## 11. Stop the Platform

Press Ctrl+C in the startup terminal.

Then execute:

```bash
bash scripts/stop-lab.sh
```

Database records and private configuration files are retained.

## Deployment Notes

This project is intended for an isolated educational network lab.

The startup and shutdown workflow was developed against an initialized WSL2 environment. A completely unattended fresh installation has not been validated.

Private SNMP provisioning and database initialization are required before the first full startup.