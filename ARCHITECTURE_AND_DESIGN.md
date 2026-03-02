# AI SRE PoC Architecture and Design

## 1. Overview
This project is a containerized SRE/observability sandbox with:
- Demo services (`pet-api-py`, `pet-api-java`) and traffic generators (`pet-worker-py`, `pet-worker-java`, optional `load-generator`)
- A synthetic error source (`error-generator`) for dashboard demos
- OpenTelemetry ingestion/routing (`otel-collector`)
- Grafana observability backends:
  - Tempo (traces)
  - Mimir (metrics)
  - Loki + Promtail (logs)
- Health probing and remediation:
  - Prometheus + Blackbox Exporter produce `probe_success`
  - Auto-remediation services:
    - `ai-agent` for Python API
    - `ai-agent-java` for Java API
    - `ai-agent-both` for both APIs

## 2. High-Level Architecture
```mermaid
flowchart LR
    user[User / Test Script] -->|HTTP :8000| apipy[pet-api-py]
    user -->|HTTP :8080| apijava[pet-api-java]
    workerpy[pet-worker-py] -->|POST/GET /pets| apipy
    workerjava[pet-worker-java] -->|POST/GET /pets| apijava
    loadgen[load-generator] -->|POST /pets| apipy

    apipy -->|OTLP HTTP :4318| otel[OTEL Collector]
    apijava -->|OTLP HTTP :4318| otel
    workerpy -->|OTLP HTTP :4318| otel
    workerjava -->|OTLP HTTP :4318| otel
    otel -->|Traces OTLP gRPC :4317| tempo[Tempo]
    otel -->|Metrics remote_write :9009| mimir[Mimir]

    dockerlogs[/Docker container logs/] --> promtail[Promtail]
    promtail -->|push :3100| loki[Loki]
    errgen[error-generator] -->|DEMO_ERROR logs| dockerlogs

    bb[Blackbox Exporter :9115] -->|probe /health| apipy
    bb -->|probe /health| apijava
    prom[Prometheus :9090] -->|scrape /probe| bb
    prom -->|remote_write :9009| mimir

    agentpy[ai-agent] -->|query probe_success| mimir
    agentpy -->|restart container via docker.sock| apipy
    agentjava[ai-agent-java] -->|query probe_success| mimir
    agentjava -->|restart container via docker.sock| apijava
    agentboth[ai-agent-both] -->|query both probe_success| mimir
    agentboth -->|restart via docker.sock| apipy
    agentboth -->|restart via docker.sock| apijava

    grafana[Grafana :3000] --> tempo
    grafana --> mimir
    grafana --> loki
```

## 3. Service Responsibilities
| Service | Purpose | Key Ports |
|---|---|---|
| `pet-api-py` | FastAPI app with `/pets` and `/health` (Python) | `8000` |
| `pet-api-java` | Spring Boot REST app with `/pets` and `/health` (Java) | `8080` |
| `pet-worker-py` | Generates periodic API traffic and traces (Python) | n/a |
| `pet-worker-java` | Generates periodic API traffic and traces (Java) | n/a |
| `error-generator` | Emits controlled demo errors (`DEMO_ERROR`) | n/a |
| `otel-collector` | Receives OTLP, exports traces/metrics | `4318` |
| `tempo` | Trace storage/query backend | `3200`, `4317` |
| `mimir` | Metrics storage/query backend | `9009` |
| `loki` | Log storage/query backend | `3100` |
| `promtail` | Tails Docker logs and sends to Loki | n/a |
| `blackbox-exporter` | HTTP probe endpoint for health checks | `9115` |
| `prometheus` | Scrapes probes and remote_writes to Mimir | `9090` |
| `ai-agent` | Monitors Python health probe and restarts `pet-api-py` | n/a |
| `ai-agent-java` | Monitors Java health probe and restarts `pet-api-java` | n/a |
| `ai-agent-both` | Monitors both probes and restarts either API as needed | n/a |
| `grafana` | UI with provisioned datasources/dashboard | `3000` |

## 4. Telemetry Design
### 4.1 Traces
- `pet-api-py`, `pet-worker-py`, `pet-api-java`, and `pet-worker-java` export OTLP HTTP to `otel-collector:4318`
- Collector exports traces to `tempo:4317`

### 4.2 Metrics
- Prometheus scrapes Blackbox exporter probing:
  - `http://pet-api-py:8000/health` (`job="pet-api-py-healthcheck"`)
  - `http://pet-api-java:8080/health` (`job="pet-api-java-healthcheck"`)
- Health signal metrics:
  - `probe_success{job="pet-api-py-healthcheck",instance="http://pet-api-py:8000/health"}`
  - `probe_success{job="pet-api-java-healthcheck",instance="http://pet-api-java:8080/health"}`
- Prometheus remote_writes to Mimir (`/api/v1/push`)
- Dashboard reads metrics from Mimir datasource

### 4.3 Logs
- Promtail tails `/var/lib/docker/containers/*/*.log`
- Promtail persists positions in `/promtail/positions.yaml` (via named volume) to avoid replay-based overcounting
- Promtail pushes logs to Loki
- Dashboard shows recent logs, demo errors, and filtered agent restart actions

## 5. Runtime Sequences
### 5.1 Request + Trace Flow
```mermaid
sequenceDiagram
    participant W as pet-worker-py or pet-worker-java
    participant API as pet-api-py or pet-api-java
    participant OC as otel-collector
    participant T as tempo

    W->>API: POST /pets
    API-->>W: 200
    W->>API: GET /pets
    API-->>W: 200
    API->>OC: OTLP traces
    W->>OC: OTLP traces
    OC->>T: OTLP traces
```

### 5.2 Health Probe + Remediation
```mermaid
sequenceDiagram
    participant P as prometheus
    participant B as blackbox-exporter
    participant API as pet-api-py or pet-api-java
    participant M as mimir
    participant A as ai-agent
    participant D as Docker

    P->>B: /probe?target=http://pet-api-py:8000/health or http://pet-api-java:8080/health
    B->>API: GET /health
    API-->>B: 200 or failure
    B-->>P: probe_success
    P->>M: remote_write probe_success
    A->>M: query probe_success
    alt probe_success == 0
      A->>D: restart matching target container
      D->>API: restart
    else probe_success == 1
      A-->>A: no action
    end
```

### 5.3 Log Flow
```mermaid
sequenceDiagram
    participant C as Docker containers
    participant PT as promtail
    participant L as loki
    participant G as grafana

    C->>PT: container log files
    PT->>L: push logs
    G->>L: query logs
    L-->>G: log streams
```

## 6. Dashboard Design
Provisioned dashboards:
- **Python App**: `http://localhost:3000/d/python-app`
  - `pet-api-py` health stat and timeline
  - Python app logs and demo errors
  - Python auto-restart count
- **Java App**: `http://localhost:3000/d/java-app`
  - `pet-api-java` health stat and timeline
  - Java app logs and demo errors
  - Java auto-restart count
- **Both Apps**: `http://localhost:3000/d/both-apps`
  - Side-by-side Python and Java health
  - Combined health timeline
  - Combined app logs and AI agent restart actions

Grafana is provisioned from:
- `grafana/provisioning/datasources/datasources.yml`
- `grafana/provisioning/dashboards/dashboards.yml`
- `grafana/dashboards/python-app.json`
- `grafana/dashboards/java-app.json`
- `grafana/dashboards/both-apps.json`

## 7. Getting Started
### 7.1 Prerequisites
- Docker Desktop with Compose v2
- Host ports available: `3000`, `3100`, `3200`, `4317`, `4318`, `8000`, `8080`, `9009`, `9090`, `9115`

### 7.2 Start (Choose Runtime)
Shared observability stack (run once, keep running):
```bash
docker compose up -d otel-collector tempo mimir loki promtail blackbox-exporter prometheus grafana
docker compose ps
```

Python services:
```bash
docker compose up -d pet-api-py pet-worker-py
docker compose ps
```

Java services:
```bash
docker compose up -d pet-api-java pet-worker-java
docker compose ps
```

Both runtimes side-by-side:
```bash
docker compose up -d pet-api-py pet-worker-py pet-api-java pet-worker-java
docker compose ps
```

Switch app runtime while shared stack stays up:
```bash
docker compose stop pet-api-py pet-worker-py
docker compose up -d pet-api-java pet-worker-java

docker compose stop pet-api-java pet-worker-java
docker compose up -d pet-api-py pet-worker-py
```

Verify shared stack is still running:
```bash
docker compose ps grafana prometheus loki mimir tempo otel-collector
```

Start one AI agent mode for your scenario:
```bash
docker compose up -d ai-agent
docker compose up -d ai-agent-java
docker compose up -d ai-agent-both
```

### 7.3 Basic Smoke Test
Python:
```bash
curl http://localhost:8000/health
curl -X POST http://localhost:8000/pets -H "Content-Type: application/json" -d "{\"name\":\"demo-pet\"}"
curl http://localhost:8000/pets
```

Java:
```bash
curl http://localhost:8080/health
curl -X POST http://localhost:8080/pets -H "Content-Type: application/json" -d "{\"name\":\"demo-pet\"}"
curl http://localhost:8080/pets
```

### 7.4 Open Grafana
- URL: `http://localhost:3000`
- Username: `admin`
- Password: `admin`
- Dashboards: `Python App`, `Java App`, `Both Apps`

### 7.5 Failure Drill (Recommended)
1. Bring service down:
```bash
docker stop pet-api-py
```
2. Watch bot behavior:
```bash
docker compose logs -f ai-agent
```
3. In dashboard, confirm:
- Health stat `1 -> 0 -> 1`
- Health timeline dip and recovery
- Auto-restart counter (`2m` window) increments
- Matching AI agent logs show `... DOWN. Restarting...` and `Restart attempted.`

For Java-only remediation:
```bash
docker compose up -d ai-agent-java
```

For both APIs remediation:
```bash
docker compose up -d ai-agent-both
```

### 7.6 Useful Logs
```bash
docker compose logs -f pet-api-py pet-worker-py pet-api-java pet-worker-java
docker compose logs -f otel-collector tempo mimir
docker compose logs -f loki promtail
docker compose logs -f prometheus blackbox-exporter ai-agent ai-agent-java ai-agent-both
```

### 7.7 Stop/Cleanup
```bash
docker compose down
```
or remove volumes too:
```bash
docker compose down -v
```

## 8. Notes and Constraints
- `pet-api-py` and `pet-api-java` data are in-memory only; restart clears pets list.
- `ai-agent` uses a restart cooldown (`RESTART_COOLDOWN_SECONDS`) to avoid rapid restart loops.
- Use one of `ai-agent`, `ai-agent-java`, or `ai-agent-both` depending on the test scenario.
- Restart metric panel is log-derived; it is filtered to `stdout` JSON log content to avoid counting Loki query-metric logs.
- Services use `latest` images; pin versions in production-like environments for stability.
