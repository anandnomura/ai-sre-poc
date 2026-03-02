# AI SRE PoC Architecture and Design

## 1. Overview
This project is a containerized SRE/observability sandbox with:
- A demo service (`pet-api`) and traffic generators (`pet-worker`, optional `load-generator`)
- A synthetic error source (`error-generator`) for dashboard demos
- OpenTelemetry ingestion/routing (`otel-collector`)
- Grafana observability backends:
  - Tempo (traces)
  - Mimir (metrics)
  - Loki + Promtail (logs)
- Health probing and remediation:
  - Prometheus + Blackbox Exporter produce `probe_success`
  - `ai-agent` restarts `pet-api` when probe health is down

## 2. High-Level Architecture
```mermaid
flowchart LR
    user[User / Test Script] -->|HTTP :8000| api[pet-api]
    worker[pet-worker] -->|POST/GET /pets| api
    loadgen[load-generator] -->|POST /pets| api

    api -->|OTLP HTTP :4318| otel[OTEL Collector]
    worker -->|OTLP HTTP :4318| otel
    otel -->|Traces OTLP gRPC :4317| tempo[Tempo]
    otel -->|Metrics remote_write :9009| mimir[Mimir]

    dockerlogs[/Docker container logs/] --> promtail[Promtail]
    promtail -->|push :3100| loki[Loki]
    errgen[error-generator] -->|DEMO_ERROR logs| dockerlogs

    bb[Blackbox Exporter :9115] -->|probe /health| api
    prom[Prometheus :9090] -->|scrape /probe| bb
    prom -->|remote_write :9009| mimir

    agent[ai-agent] -->|query probe_success| mimir
    agent -->|restart container via docker.sock| api

    grafana[Grafana :3000] --> tempo
    grafana --> mimir
    grafana --> loki
```

## 3. Service Responsibilities
| Service | Purpose | Key Ports |
|---|---|---|
| `pet-api` | FastAPI app with `/pets` and `/health` | `8000` |
| `pet-worker` | Generates periodic API traffic and traces | n/a |
| `error-generator` | Emits controlled demo errors (`DEMO_ERROR`) | n/a |
| `otel-collector` | Receives OTLP, exports traces/metrics | `4318` |
| `tempo` | Trace storage/query backend | `3200`, `4317` |
| `mimir` | Metrics storage/query backend | `9009` |
| `loki` | Log storage/query backend | `3100` |
| `promtail` | Tails Docker logs and sends to Loki | n/a |
| `blackbox-exporter` | HTTP probe endpoint for health checks | `9115` |
| `prometheus` | Scrapes probes and remote_writes to Mimir | `9090` |
| `ai-agent` | Monitors `probe_success`, restarts `pet-api` on failure | n/a |
| `grafana` | UI with provisioned datasources/dashboard | `3000` |

## 4. Telemetry Design
### 4.1 Traces
- `pet-api` and `pet-worker` export OTLP HTTP to `otel-collector:4318`
- Collector exports traces to `tempo:4317`

### 4.2 Metrics
- Prometheus scrapes Blackbox exporter probing `http://pet-api:8000/health`
- Health signal metric is `probe_success{job="pet-api-healthcheck",instance="http://pet-api:8000/health"}`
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
    participant W as pet-worker
    participant API as pet-api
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
    participant API as pet-api
    participant M as mimir
    participant A as ai-agent
    participant D as Docker

    P->>B: /probe?target=http://pet-api:8000/health
    B->>API: GET /health
    API-->>B: 200 or failure
    B-->>P: probe_success
    P->>M: remote_write probe_success
    A->>M: query probe_success
    alt probe_success == 0
      A->>D: restart pet-api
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
Provisioned dashboard: **AI SRE Overview**
- URL: `http://localhost:3000/d/ai-sre-overview/ai-sre-overview`
- Panels include:
  - `pet-api Health (probe_success)` stat
  - `pet-api Health Timeline`
  - `Auto-Restarts (2m)` from filtered `ai-agent` restart-action logs
  - `AI Agent Restart Actions` logs panel
  - `Demo Errors (error-generator)` logs panel
  - Log rate and recent logs

Grafana is provisioned from:
- `grafana/provisioning/datasources/datasources.yml`
- `grafana/provisioning/dashboards/dashboards.yml`
- `grafana/dashboards/ai-sre-overview.json`

## 7. Getting Started
### 7.1 Prerequisites
- Docker Desktop with Compose v2
- Host ports available: `3000`, `3100`, `3200`, `4317`, `4318`, `8000`, `9009`, `9090`, `9115`

### 7.2 Start
```bash
docker compose up -d
docker compose ps
```

### 7.3 Basic Smoke Test
```bash
curl http://localhost:8000/health
curl -X POST http://localhost:8000/pets -H "Content-Type: application/json" -d "{\"name\":\"demo-pet\"}"
curl http://localhost:8000/pets
```

### 7.4 Open Grafana
- URL: `http://localhost:3000`
- Username: `admin`
- Password: `admin`
- Dashboard: `AI SRE Overview`

### 7.5 Failure Drill (Recommended)
1. Bring service down:
```bash
docker stop pet-api
```
2. Watch bot behavior:
```bash
docker compose logs -f ai-agent
```
3. In dashboard, confirm:
- Health stat `1 -> 0 -> 1`
- Health timeline dip and recovery
- Auto-restart counter (`2m` window) increments
- `AI Agent Restart Actions` shows `pet-api DOWN. Restarting...` and `Restart attempted.`

### 7.6 Useful Logs
```bash
docker compose logs -f pet-api pet-worker
docker compose logs -f otel-collector tempo mimir
docker compose logs -f loki promtail
docker compose logs -f prometheus blackbox-exporter ai-agent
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
- `pet-api` data is in-memory only; restart clears pets list.
- `ai-agent` uses a restart cooldown (`RESTART_COOLDOWN_SECONDS`) to avoid rapid restart loops.
- Restart metric panel is log-derived; it is filtered to `stdout` JSON log content to avoid counting Loki query-metric logs.
- Services use `latest` images; pin versions in production-like environments for stability.
