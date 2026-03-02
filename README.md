# AI SRE PoC

Minimal observability/SRE playground with:
- `pet-api` + `pet-worker`
- `error-generator` for demo error events
- OpenTelemetry Collector
- Tempo, Mimir, Loki, Promtail, Grafana
- Prometheus + Blackbox Exporter for real service health probes
- Auto-remediation bot (`ai-agent`) that restarts `pet-api` when health probe fails

## Quickstart
```bash
docker compose up -d
docker compose ps
curl http://localhost:8000/health
```

Grafana:
- URL: `http://localhost:3000`
- Username: `admin`
- Password: `admin`

Default dashboard:
- `http://localhost:3000/d/ai-sre-overview/ai-sre-overview`

## SRE Drill (Down -> Detect -> Recover)
1. Stop the API:
```bash
docker stop pet-api
```
2. Watch recovery:
```bash
docker compose logs -f ai-agent
```
3. In Grafana dashboard (`AI SRE Overview`), confirm:
- `pet-api Health (probe_success)` goes `1 -> 0 -> 1`
- `pet-api Health Timeline` drops then recovers
- `Auto-Restarts (2m)` increments
- `AI Agent Restart Actions` shows restart log lines
- `Demo Errors (error-generator)` continuously shows `DEMO_ERROR` events

## Architecture and Design
See the full design, diagrams, and runtime sequences here:
- [ARCHITECTURE_AND_DESIGN.md](./ARCHITECTURE_AND_DESIGN.md)

## Next Useful Commands
```bash
python load-generator/load.py
docker compose logs -f pet-api pet-worker otel-collector
docker compose logs -f loki promtail tempo mimir prometheus blackbox-exporter ai-agent
```
