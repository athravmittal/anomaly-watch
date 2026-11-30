package com.anomalywatch.entity;
import jakarta.persistence.*;
import java.time.Instant;
@Entity @Table(name="behavioural_sessions")
public class BehaviouralSession {
 @Id public String id;
 @Column(name="dataset_id") public String datasetId;
 @Column(name="user_id") public String userId;
 public String department;
 @Column(name="started_at") public Instant startedAt;
 @Column(name="ended_at") public Instant endedAt;
 @Column(name="ground_truth") public Integer groundTruth;
 public String status;
 @Version public long revision;
 public BehaviouralSession(){}
}
