import requests
import random

count = random.randint(10, 50)
print(f"Generating {count} requests...")

for i in range(count):
    requests.post("http://localhost:8000/pets", json={"name": f"load-{i}"})

print("Load generation complete.")