import time
import requests
import os
import docker

MIMIR_QUERY = os.getenv("MIMIR_QUERY", "http://localhost:9009/prometheus/api/v1/query")
TARGET_QUERY = os.getenv(
    "TARGET_QUERY",
    'probe_success{job="pet-api-healthcheck",instance="http://pet-api:8000/health"}',
)
TARGET_CONTAINER = os.getenv("TARGET_CONTAINER", "pet-api")
CHECK_INTERVAL_SECONDS = int(os.getenv("CHECK_INTERVAL_SECONDS", "15"))
RESTART_COOLDOWN_SECONDS = int(os.getenv("RESTART_COOLDOWN_SECONDS", "45"))
docker_client = docker.from_env()
last_restart_time = 0.0

while True:
    try:
        response = requests.get(MIMIR_QUERY, params={"query": TARGET_QUERY}, timeout=10)
        data = response.json()

        if data["data"]["result"]:
            value = float(data["data"]["result"][0]["value"][1])
            if value == 0:
                now = time.time()
                if (now - last_restart_time) >= RESTART_COOLDOWN_SECONDS:
                    print(f"{TARGET_CONTAINER} DOWN. Restarting...")
                    docker_client.containers.get(TARGET_CONTAINER).restart(timeout=10)
                    last_restart_time = now
                    time.sleep(10)
                    print("Restart attempted.")
                else:
                    print(f"{TARGET_CONTAINER} still down, waiting for cooldown.")
            else:
                print(f"{TARGET_CONTAINER} healthy.")
        else:
            print("No data yet.")
    except Exception as e:
        print("Agent error:", e)

    time.sleep(CHECK_INTERVAL_SECONDS)
