package com.example.petapi;

import io.opentelemetry.api.GlobalOpenTelemetry;
import io.opentelemetry.api.OpenTelemetry;
import io.opentelemetry.api.trace.Span;
import io.opentelemetry.api.trace.StatusCode;
import io.opentelemetry.api.trace.Tracer;
import io.opentelemetry.context.Scope;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;
import java.util.concurrent.CopyOnWriteArrayList;

@RestController
public class PetController {
    private static final Logger log = LoggerFactory.getLogger(PetController.class);
    private static final Tracer tracer = GlobalOpenTelemetry.getTracer("pet-api-java");
    private final List<String> pets = new CopyOnWriteArrayList<>();

    @GetMapping("/pets")
    public List<String> getPets() {
        Span span = tracer.spanBuilder("get_pets").startSpan();
        try (Scope scope = span.makeCurrent()) {
            log.info("Fetching pets");
            return pets;
        } catch (Exception e) {
            span.recordException(e);
            span.setStatus(StatusCode.ERROR, "Failed to fetch pets");
            throw e;
        } finally {
            span.end();
        }
    }

    @PostMapping("/pets")
    public ResponseEntity<Map<String, String>> addPet(@RequestBody PetRequest request) {
        Span span = tracer.spanBuilder("add_pet").startSpan();
        try (Scope scope = span.makeCurrent()) {
            log.info("Adding pet {}", request.name());
            pets.add(request.name());
            return ResponseEntity.ok(Map.of("status", "added"));
        } catch (Exception e) {
            span.recordException(e);
            span.setStatus(StatusCode.ERROR, "Failed to add pet");
            throw e;
        } finally {
            span.end();
        }
    }

    @GetMapping("/health")
    public Map<String, String> health() {
        return Map.of("status", "ok");
    }
}