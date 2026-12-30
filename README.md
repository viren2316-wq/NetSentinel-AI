# NetSentinel-AI

A self-hosted network monitoring and security operations platform with a local AI assistant for network investigation, incident analysis and administrator-approved remediation.

NetSentinel-AI combines network telemetry, firewall monitoring, intrusion detection and configuration compliance within a single web interface. The project runs in an isolated Docker network lab on WSL2 without requiring an external AI API.

## Features

| Network Operations | Security Operations |
| --- | --- |
| Live network traffic visualization | Suricata intrusion detection |
| SNMPv3 performance monitoring | IDS and firewall event correlation |
| ICMP availability monitoring | Security incident investigation |
| Network interface statistics | Repeated connection anomaly detection |
| Centralized Syslog collection | Configuration drift detection |
| SNMPv3 trap collection | Proactive security notifications |

### AI Assistant

- Natural language network investigation
- Voice commands using local speech recognition
- Spoken responses
- Evidence-based incident analysis
- Conversational investigation context
- Restricted recommendation selection
- Stale monitoring data identification
- Administrator-approved service recovery

The assistant operates in read-only mode. Remediation is handled separately through a restricted executor that requires explicit administrator approval.

## Architecture

```mermaid
flowchart TD
    C["Client - 10.77.10.10"]
    R["Router / iptables Firewall"]
    W["Web Server - 10.77.20.10"]
    IDS["Suricata IDS"]

    C --> R
    R --> W
    R --> IDS

    R --> F["Firewall Collector"]
    R --> S["SNMPv3 / ICMP Monitoring"]
    R --> L["Syslog / SNMP Trap Collectors"]
    R --> D["Configuration Drift Monitor"]
    IDS --> I["IDS Collector"]

    F --> DB[("PostgreSQL")]
    S --> DB
    L --> DB
    D --> DB
    I --> DB

    DB --> API["FastAPI Backend"]
    API --> UI["React Dashboard"]
    API --> AI["Local AI Assistant"]
    AI --> O["Ollama / Llama 3.2"]
    UI --> V["Voice Interface"]
    V --> STT["Whisper.cpp"]
```

## Network Lab

| Component | Address | Purpose |
| --- | --- | --- |
| Client | 10.77.10.10 | Controlled traffic generation |
| Router | 10.77.10.2 / 10.77.20.2 | Routing and firewall enforcement |
| Web Server | 10.77.20.10 | Application service |
| Router Telemetry Interface | 10.77.30.2 | SNMP and management telemetry |
| Monitoring Host | 10.77.30.1 | Telemetry collection |

The client is permitted to access the web service on TCP port 8080. Access to TCP port 8081 is blocked and used for controlled security monitoring tests.

## Dashboard

### Network Topology and Monitoring

![Network monitoring](assets/screenshots/01_network_topology_monitoring.png)

### Live Firewall Traffic Visualization

![Live firewall traffic](assets/screenshots/02_live_firewall_visualization.png)

Green markers represent allowed traffic, while red markers represent blocked traffic.

### Security Operations

![Security operations](assets/screenshots/03_security_operations_dashboard.png)

Suricata alerts are correlated with firewall records using network connection attributes and event timestamps. Repeated alerts belonging to the same connection attempt are grouped into incidents.

### AI Voice Assistant

![AI assistant](assets/screenshots/04_ai_voice_assistant.png)

The assistant uses locally collected evidence to investigate incidents and provide recommended next steps.

## Security and Automation

### Configuration Drift Detection

The current IPv4 firewall filter table and forwarding state are compared against an approved configuration baseline.

- SHA-256 configuration fingerprints
- Rule difference detection
- Continuous configuration polling
- Historical change and recovery records
- Separation of operational and controlled test events
- No automatic firewall modification

### Administrator-Approved Remediation

The remediation workflow supports restricted recovery of the lab web server.

1. Detect consecutive unreachable device samples.
2. Create a remediation proposal.
3. Require explicit administrator approval.
4. Execute the permitted recovery action.
5. Verify fresh ICMP reachability.
6. Record the outcome in an audit log.

## Technology Stack

| Layer | Technologies |
| --- | --- |
| Environment | Kali Linux, WSL2, Docker Compose |
| Networking | Linux routing, iptables, NFLOG, tcpdump |
| Network monitoring | SNMPv3, ICMP, Net-SNMP |
| Intrusion detection | Suricata |
| Backend | Python, FastAPI |
| Database | PostgreSQL 16 |
| Frontend | React, TypeScript, Vite |
| Local AI | Ollama, Llama 3.2 3B |
| Speech recognition | Whisper.cpp, Tiny English model |

## Getting Started

### Requirements

- Linux or a compatible WSL2 environment
- Docker Engine and Docker Compose
- Python with virtual environment support
- Node.js 24 and npm
- Net-SNMP utilities
- Ollama
- Whisper.cpp for voice input

### Install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Build the frontend:

```bash
cd frontend
npm ci
npm run build
cd ..
```

Download the local AI model:

```bash
ollama pull llama3.2:3b
```

Create a private environment configuration:

```bash
cp .env.example .env
chmod 600 .env
```

Configure a strong PostgreSQL password in `.env`.

### Initial configuration

A new installation requires initialization of the PostgreSQL schemas and private SNMPv3 agent, client and trap receiver configurations before starting the complete monitoring stack.

These credentials and persistent SNMP state files are intentionally excluded from the repository.

The startup scripts are intended for an initialized environment. Fresh installation instructions and configuration requirements are documented in `docs/SETUP.md`.

### Start the platform

```bash
bash scripts/start-lab.sh
```

Open the dashboard:

http://127.0.0.1:8000

The startup script launches the Docker lab, telemetry collectors, local AI server and FastAPI backend.

### Stop the platform

Press `Ctrl+C` in the startup terminal, then run:

```bash
bash scripts/stop-lab.sh
```

PostgreSQL data is preserved.

## Example AI Queries

- What is the current network health?
- Investigate the latest security incident.
- Which firewall events were confirmed blocked?
- Is my router configuration compliant?
- Summarize recent SNMP notifications.
- What remediation actions should be considered?

## Validation Results

| Test | Result |
| --- | --- |
| Segmented network connectivity | Passed |
| Allowed and blocked firewall traffic | Passed |
| Firewall event ingestion | Passed |
| IDS and firewall correlation | Passed |
| SNMPv3 performance polling | Passed |
| ICMP failure and recovery monitoring | Passed |
| Centralized Syslog collection | Passed |
| Automatic SNMP agent startup traps | Passed |
| Configuration drift and recovery | Passed |
| Administrator-approved web server recovery | Passed |
| Voice assistant interaction | Passed |
| AI security guardrail unit tests | 6 of 6 passed |
| Automated service startup | Passed |

## Security Considerations and Limitations

- Designed for a controlled local lab, not production deployment.
- The database and web API are bound to localhost.
- SNMPv3 uses SHA-256 authentication and AES encryption.
- Syslog collection uses local UDP telemetry.
- Unmatched IDS alerts are not considered confirmed allowed traffic.
- Controlled test notifications are distinguished from operational evidence.
- Stale monitoring data is not presented as current device status.
- Automatic SNMP interface-change traps remain unverified.
- Configuration compliance currently covers IPv4 forwarding and firewall filter-table rules.
- The application does not implement production-grade multi-user authentication or authorization.
- Secrets, generated logs, virtual environments and persistent state are excluded from version control.

## Author

Viren Parmar

Network Security | Cybersecurity | Network Automation | AI Assisted Security Operations