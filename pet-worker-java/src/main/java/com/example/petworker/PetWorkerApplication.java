package com.example.petworker;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class PetWorkerApplication {
    public static void main(String[] args) {
        OpenTelemetryConfig.init();
        SpringApplication.run(PetWorkerApplication.class, args);
    }
}