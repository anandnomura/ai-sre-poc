package com.example.petworker;

import io.opentelemetry.api.GlobalOpenTelemetry;
import io.opentelemetry.api.trace.Span;
import io.opentelemetry.api.trace.StatusCode;
import io.opentelemetry.api.trace.Tracer;
import io.opentelemetry.context.Scope;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.CommandLineRunner;
import org.springframework.stereotype.Component;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.Random;

@Component
public class WorkerLoop implements CommandLineRunner {
    private static final Logger log = LoggerFactory.getLogger(WorkerLoop.class);
    private static final Tracer tracer = GlobalOpenTelemetry.getTracer("pet-worker-java");

    private final HttpClient client = HttpClient.newBuilder()
        .connectTimeout(Duration.ofSeconds(3))
        .build();

    private final Random random = new Random();

    @Override
    public void run(String... args) {
        String baseUrl = System.getenv().getOrDefault("PET_API_URL", "http://pet-api-java:8080");

        while (true) {
            Span span = tracer.spanBuilder("worker_cycle").startSpan();
            try (Scope scope = span.makeCurrent()) {
                String petName = "pet-" + random.nextInt(1000);
                postPet(baseUrl, petName);
                getPets(baseUrl);
                log.info("Worker cycle complete");
            } catch (Exception e) {
                span.recordException(e);
                span.setStatus(StatusCode.ERROR, "Worker cycle failed");
                log.error("Worker error: {}", e.getMessage());
            } finally {
                span.end();
            }

            sleepSeconds(5);
        }
    }

    private void postPet(String baseUrl, String petName) throws Exception {
        String payload = "{\"name\":\"" + petName + "\"}";
        HttpRequest request = HttpRequest.newBuilder()
            .uri(URI.create(baseUrl + "/pets"))
            .header("Content-Type", "application/json")
            .POST(HttpRequest.BodyPublishers.ofString(payload))
            .timeout(Duration.ofSeconds(5))
            .build();

        client.send(request, HttpResponse.BodyHandlers.discarding());
    }

    private void getPets(String baseUrl) throws Exception {
        HttpRequest request = HttpRequest.newBuilder()
            .uri(URI.create(baseUrl + "/pets"))
            .GET()
            .timeout(Duration.ofSeconds(5))
            .build();

        client.send(request, HttpResponse.BodyHandlers.discarding());
    }

    private void sleepSeconds(int seconds) {
        try {
            Thread.sleep(seconds * 1000L);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }
}
