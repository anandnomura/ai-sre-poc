import time
import requests
import random
import os
import logging
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace.export import BatchSpanProcessor
resource = Resource.create({"service.name": os.getenv("OTEL_SERVICE_NAME", "pet-worker-py")})
provider = TracerProvider(resource=resource)
trace.set_tracer_provider(provider)
otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT")
span_exporter = OTLPSpanExporter(endpoint=f"{otlp_endpoint}/v1/traces")
provider.add_span_processor(BatchSpanProcessor(span_exporter))
logging.basicConfig(level=logging.INFO)
while True:
	try:
		pet_name = f"pet-{random.randint(1,1000)}"
		pet_api_url = os.getenv("PET_API_URL", "http://pet-api-py:8000")
		requests.post(f"{pet_api_url}/pets", json={"name": pet_name})
		requests.get(f"{pet_api_url}/pets")
		logging.info("Worker cycle complete")
	except Exception as e:
		logging.error(f"Worker error: {e}")
	time.sleep(5)
