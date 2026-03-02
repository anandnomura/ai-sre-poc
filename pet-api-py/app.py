import logging
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List
import os

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.logging import LoggingInstrumentor

resource = Resource.create({"service.name": os.getenv("OTEL_SERVICE_NAME", "pet-api-py")})
provider = TracerProvider(resource=resource)
trace.set_tracer_provider(provider)
otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT")
span_exporter = OTLPSpanExporter()
provider.add_span_processor(BatchSpanProcessor(span_exporter))
app = FastAPI()
FastAPIInstrumentor.instrument_app(app)
LoggingInstrumentor().instrument(set_logging_format=True)
pets: List[str] = []
class Pet(BaseModel):
	name: str
@app.get("/pets")
def get_pets():
	logging.info("Fetching pets")
	return pets
@app.post("/pets")
def add_pet(pet: Pet):
	logging.info(f"Adding pet {pet.name}")
	pets.append(pet.name)
	return {"status": "added"}
@app.get("/health")
def health():
	return {"status": "ok"}
