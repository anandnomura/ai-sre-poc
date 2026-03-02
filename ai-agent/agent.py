import time
import requests
import os
import docker
import json

MIMIR_QUERY = os.getenv("MIMIR_QUERY", "http://localhost:9009/prometheus/api/v1/query")
CHECK_INTERVAL_SECONDS = int(os.getenv("CHECK_INTERVAL_SECONDS", "15"))
RESTART_COOLDOWN_SECONDS = int(os.getenv("RESTART_COOLDOWN_SECONDS", "45"))
docker_client = docker.from_env()
last_restart_times = {}


def load_targets():
    targets_json = os.getenv("TARGETS_JSON", "").strip()
    if targets_json:
        parsed = json.loads(targets_json)
        if not isinstance(parsed, list) or len(parsed) == 0:
            raise ValueError("TARGETS_JSON must be a non-empty JSON list.")

        targets = []
        for item in parsed:
            query = item.get("query")
            container = item.get("container")
            name = item.get("name", container)
            if not query or not container:
                raise ValueError("Each target in TARGETS_JSON must include query and container.")
            targets.append({"name": name, "query": query, "container": container})
        return targets

    target_query = os.getenv(
        "TARGET_QUERY",
        'probe_success{job="pet-api-py-healthcheck",instance="http://pet-api-py:8000/health"}',
    )
    target_container = os.getenv("TARGET_CONTAINER", "pet-api-py")
    return [{"name": target_container, "query": target_query, "container": target_container}]


def query_probe_value(query):
    response = requests.get(MIMIR_QUERY, params={"query": query}, timeout=10)
    data = response.json()
    result = data.get("data", {}).get("result", [])
    if not result:
        return None
    return float(result[0]["value"][1])


targets = load_targets()
print(f"Configured targets: {[t['name'] for t in targets]}", flush=True)

while True:
    for target in targets:
        try:
            value = query_probe_value(target["query"])
            if value is None:
                print(f"{target['name']}: No data yet.", flush=True)
                continue

            if value == 0:
                now = time.time()
                last_restart_time = last_restart_times.get(target["container"], 0.0)
                if (now - last_restart_time) >= RESTART_COOLDOWN_SECONDS:
                    print(f"{target['container']} DOWN. Restarting...", flush=True)
                    docker_client.containers.get(target["container"]).restart(timeout=10)
                    last_restart_times[target["container"]] = now
                    print("Restart attempted.", flush=True)
                else:
                    print(
                        f"{target['container']} still down, waiting for cooldown.",
                        flush=True,
                    )
            else:
                print(f"{target['container']} healthy.", flush=True)
        except Exception as e:
            print(f"Agent error for {target['name']}: {e}", flush=True)

    time.sleep(CHECK_INTERVAL_SECONDS)
