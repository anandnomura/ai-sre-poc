import os
import random
import time
import traceback

import requests

interval = int(os.getenv("ERROR_INTERVAL_SECONDS", "8"))
pet_api_url = os.getenv("PET_API_URL", "http://pet-api-py:8000")

while True:
    try:
        # Force a predictable demo error in logs every cycle.
        raise RuntimeError("DEMO_ERROR: synthetic failure for Grafana demo panel")
    except Exception as exc:
        print(f"DEMO_ERROR: {exc}", flush=True)
        print(traceback.format_exc().strip(), flush=True)

    try:
        # Optional noisy call to show HTTP-side failures occasionally.
        requests.get(f"{pet_api_url}/does-not-exist", timeout=2)
    except Exception as exc:
        print(f"DEMO_ERROR: request failure: {exc}", flush=True)

    # Random jitter makes log stream feel realistic for demos.
    time.sleep(interval + random.randint(0, 3))
