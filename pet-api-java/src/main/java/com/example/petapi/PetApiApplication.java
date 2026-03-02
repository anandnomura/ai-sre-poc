package com.example.petapi;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class PetApiApplication {
    public static void main(String[] args) {
        OpenTelemetryConfig.init();
        SpringApplication.run(PetApiApplication.class, args);
    }
}