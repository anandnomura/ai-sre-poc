# AI SRE PoC

Minimal observability/SRE playground with:
- `pet-api-py` + `pet-worker-py` (Python)
- `pet-api-java` + `pet-worker-java` (Java)
- `error-generator` for demo error events
- OpenTelemetry Collector
- Tempo, Mimir, Loki, Promtail, Grafana
- Prometheus + Blackbox Exporter for real service health probes
- Auto-remediation bots:
  - `ai-agent` (Python target)
  - `ai-agent-java` (Java target)
  - `ai-agent-both` (Python + Java targets)

## Get Started

Start shared observability stack (run once, keep it running):
```bash
docker compose up -d otel-collector tempo mimir loki promtail blackbox-exporter prometheus grafana
```

Run app runtimes on top of that shared stack:

```bash
# Python app pair
docker compose up -d pet-api-py pet-worker-py
curl http://localhost:8000/health

# Java app pair
docker compose up -d pet-api-java pet-worker-java
curl http://localhost:8080/health

# Both app pairs side by side
docker compose up -d pet-api-py pet-worker-py pet-api-java pet-worker-java
```

Switch runtime without restarting Grafana/Prometheus/Loki/Mimir:
```bash
# Switch to Java-only apps
docker compose stop pet-api-py pet-worker-py
docker compose up -d pet-api-java pet-worker-java

# Switch back to Python-only apps
docker compose stop pet-api-java pet-worker-java
docker compose up -d pet-api-py pet-worker-py
```

Verify shared stack is still running after switch:
```bash
docker compose ps grafana prometheus loki mimir tempo otel-collector
```

## AI Agent Modes

Start exactly one mode for your test scenario:

```bash
# Python only remediation
docker compose up -d ai-agent

# Java only remediation
docker compose up -d ai-agent-java

# Remediation for both Python and Java
docker compose up -d ai-agent-both
```

Before switching agent mode, stop the previous one:
```bash
docker compose stop ai-agent ai-agent-java ai-agent-both
```

Watch agent logs:
```bash
docker compose logs -f ai-agent ai-agent-java ai-agent-both
```

Grafana:
- URL: `http://localhost:3000`
- Username: `admin`
- Password: `admin`

Dashboards:
- Python App: `http://localhost:3000/d/python-app`
- Java App: `http://localhost:3000/d/java-app`
- Both Apps: `http://localhost:3000/d/both-apps`

## SRE Drill 1: Python Only (Auto-Restart Test)

1. Start Python app pair and Python agent:
```bash
docker compose up -d pet-api-py pet-worker-py ai-agent
```
2. Stop Python API:
```bash
docker stop pet-api-py
```
3. Confirm restart:
```bash
docker compose logs -f ai-agent
docker compose ps pet-api-py
```
Expected: `pet-api-py DOWN. Restarting...` then `Restart attempted.`

## SRE Drill 2: Java Only (Auto-Restart Test)

1. Start Java app pair and Java agent:
```bash
docker compose up -d pet-api-java pet-worker-java ai-agent-java
```
2. Stop Java API:
```bash
docker stop pet-api-java
```
3. Confirm restart:
```bash
docker compose logs -f ai-agent-java
docker compose ps pet-api-java
```
Expected: `pet-api-java DOWN. Restarting...` then `Restart attempted.`

## SRE Drill 3: Both Apps (Auto-Restart Test)

1. Start both app pairs and both-target agent:
```bash
docker compose up -d pet-api-py pet-worker-py pet-api-java pet-worker-java ai-agent-both
```
2. Stop both APIs:
```bash
docker stop pet-api-py
docker stop pet-api-java
```
3. Confirm both were restarted:
```bash
docker compose logs -f ai-agent-both
docker compose ps pet-api-py pet-api-java
```
Expected: restart actions for both `pet-api-py` and `pet-api-java`.

## Architecture and Design
See the full design, diagrams, and runtime sequences here:
- [ARCHITECTURE_AND_DESIGN.md](./ARCHITECTURE_AND_DESIGN.md)

## Next Useful Commands
```bash
python load-generator/load.py
docker compose logs -f pet-api-py pet-worker-py pet-api-java pet-worker-java otel-collector
docker compose logs -f loki promtail tempo mimir prometheus blackbox-exporter ai-agent ai-agent-java ai-agent-both
docker compose ps grafana prometheus loki mimir tempo otel-collector
```
