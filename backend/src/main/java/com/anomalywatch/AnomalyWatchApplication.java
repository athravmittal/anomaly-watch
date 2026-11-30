package com.anomalywatch;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.scheduling.annotation.EnableScheduling;
@SpringBootApplication @EnableScheduling
public class AnomalyWatchApplication {
 public static void main(String[] args) { SpringApplication.run(AnomalyWatchApplication.class,args); }
}
