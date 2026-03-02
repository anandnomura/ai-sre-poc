package com.example.petworker;

import io.opentelemetry.api.GlobalOpenTelemetry;
import io.opentelemetry.api.common.AttributeKey;
import io.opentelemetry.api.common.Attributes;
import io.opentelemetry.sdk.OpenTelemetrySdk;
import io.opentelemetry.sdk.resources.Resource;
import io.opentelemetry.sdk.trace.SdkTracerProvider;

public final class OpenTelemetryConfig {
    private OpenTelemetryConfig() {}

    public static void init() {
        String serviceName = System.getenv().getOrDefault("OTEL_SERVICE_NAME", "pet-worker-java");

        Resource resource = Resource.getDefault().merge(
            Resource.create(Attributes.of(AttributeKey.stringKey("service.name"), serviceName))
        );

        SdkTracerProvider tracerProvider = SdkTracerProvider.builder()
            .setResource(resource)
            .build();

        OpenTelemetrySdk sdk = OpenTelemetrySdk.builder()
            .setTracerProvider(tracerProvider)
            .build();

        try {
            GlobalOpenTelemetry.set(sdk);
        } catch (IllegalStateException ignored) {
            // Global OpenTelemetry may already be initialized.
        }

        Runtime.getRuntime().addShutdownHook(new Thread(tracerProvider::shutdown));
    }
}