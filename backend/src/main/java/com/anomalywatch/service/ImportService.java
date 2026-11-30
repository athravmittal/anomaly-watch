package com.anomalywatch.service;
import com.anomalywatch.client.MlClient;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.util.*;
import java.sql.Timestamp;
import java.time.Instant;
@Service
public class ImportService {
 private final JdbcTemplate db;private final MlClient ml;private final Json json;
 public ImportService(JdbcTemplate d,MlClient m,Json j){db=d;ml=m;json=j;}
 private Timestamp time(Object value){return Timestamp.from(Instant.parse(value.toString()));}
 @SuppressWarnings("unchecked") @Transactional public void sessions(String datasetId){
  var data=ml.get("/ml/datasets/"+datasetId);var sessions=(List<Map<String,Object>>)data.get("sessions");
  for(var s:sessions){
   db.update("insert into behavioural_sessions(id,dataset_id,user_id,department,started_at,ended_at,ground_truth) values(?,?,?,?,?,?,?) on conflict(id) do nothing",s.get("id"),datasetId,s.get("userId"),s.get("department"),time(s.get("startedAt")),time(s.get("endedAt")),s.get("label"));
   var events=(List<Map<String,Object>>)s.get("events");
   for(int i=0;i<events.size();i++){var e=events.get(i);db.update("insert into session_events(id,session_id,position,timestamp,type,resource,description,metadata) values(?,?,?,?,?,?,?,?) on conflict(session_id,position) do nothing",UUID.randomUUID(),s.get("id"),i,time(e.get("timestamp")),e.get("type"),e.get("resource"),e.get("description"),json.write(e));}
  }
  db.update("update datasets set status='PROCESSED',report=? where id=?",json.write(data.get("report")),datasetId);
 }
 @SuppressWarnings("unchecked") @Transactional public void models(String datasetId){
  var response=ml.get("/ml/models?datasetId="+datasetId);
  for(var m:(List<Map<String,Object>>)response.get("models")){
   UUID id=UUID.fromString(m.get("id").toString());
   db.update("insert into model_versions(id,dataset_id,architecture,name,trained_at,mode,metadata,artifact) values(?,?,?,?,?,?,?,?) on conflict(id) do nothing",id,datasetId,m.get("architecture"),m.get("name"),time(m.get("trainedAt")),m.get("mode"),json.write(m),m.get("artifact"));
   db.update("insert into model_evaluations(model_id,metrics) values(?,?) on conflict(model_id) do nothing",id,json.write(m.get("metrics")));
  }
 }
 @SuppressWarnings("unchecked") @Transactional public void scores(Map<String,Object> payload){
  for(var s:(List<Map<String,Object>>)payload.get("scores")){
   db.update("insert into anomaly_scores(session_id,model_id,architecture,score,reconstruction_error,top_signal,explanation,evidence) values(?,?,?,?,?,?,?,?) on conflict(session_id,model_id) do nothing",s.get("sessionId"),UUID.fromString(s.get("versionId").toString()),s.get("architecture"),s.get("score"),s.get("reconstructionError"),s.get("topSignal"),s.get("explanation"),json.write(s));
  }
 }
}
