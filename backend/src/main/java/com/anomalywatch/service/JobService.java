package com.anomalywatch.service;
import com.anomalywatch.client.MlClient;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.server.ResponseStatusException;
import static org.springframework.http.HttpStatus.*;
import java.util.*;
@Service
public class JobService {
 private final JdbcTemplate db;private final MlClient ml;private final Json json;private final AuditService audit;private final ImportService imports;private final SessionService sessions;
 public JobService(JdbcTemplate d,MlClient m,Json j,AuditService a,ImportService i,SessionService s){db=d;ml=m;json=j;audit=a;imports=i;sessions=s;}
 public Map<String,Object> start(String kind,String dataset,String endpoint,Map<String,Object> body){
  body=new HashMap<>(body);body.put("datasetId",dataset);var mlJob=ml.post(endpoint,body);UUID id=UUID.randomUUID();var auth=SecurityContextHolder.getContext().getAuthentication();String actor=auth==null?"ML Engine":auth.getName();String role=auth==null?"SYSTEM":auth.getAuthorities().toString();
  db.update("insert into jobs(id,ml_job_id,kind,dataset_id,status,actor,actor_role) values(?,?,?,?,?,?,?)",id,UUID.fromString(mlJob.get("id").toString()),kind,dataset,"QUEUED",actor,role);
  audit.recordAs(actor,role,kind+"_STARTED",dataset,"Job "+id);return get(id);
 }
 public Map<String,Object> get(UUID id){var rows=db.queryForList("select id,kind,dataset_id as \"datasetId\",status,progress,detail,result,created_at as \"createdAt\" from jobs where id=?",id);if(rows.isEmpty())throw new ResponseStatusException(NOT_FOUND,"Job not found");var row=rows.getFirst();row.put("result",json.object((String)row.get("result")));return row;}
 public Map<String,Object> latest(String kind){var rows=db.queryForList("select id from jobs where kind=? order by created_at desc limit 1",kind);return rows.isEmpty()?Map.of("status","IDLE"):get((UUID)rows.getFirst().get("id"));}
 @Scheduled(fixedDelay=1500) public void poll(){
  for(var row:db.queryForList("select * from jobs where status in ('QUEUED','RUNNING') order by created_at")){
   try{
    var state=ml.get("/ml/jobs/"+row.get("ml_job_id"));String status=state.get("status").toString();String kind=row.get("kind").toString();String dataset=row.get("dataset_id").toString();
    if(status.equals("COMPLETED")){
     @SuppressWarnings("unchecked") var result=(Map<String,Object>)state.get("result");
     if(kind.equals("PREPROCESS")){imports.sessions(dataset);sessions.config("active_dataset",dataset);}
     if(kind.equals("TRAIN")){imports.models(dataset);for(String arch:List.of("lstm","transformer","hybrid"))if(db.queryForObject("select count(*) from model_versions where dataset_id=? and architecture=?",Long.class,dataset,arch)>0)imports.scores(ml.post("/ml/score",Map.of("datasetId",dataset,"architecture",arch)));}
     if(kind.equals("SCORE")){imports.models(dataset);imports.scores(result);}
     if(kind.equals("TRANSFER"))db.update("insert into transfer_learning_experiments(id,dataset_id,result) values(?,?,?) on conflict do nothing",UUID.fromString(result.get("id").toString()),dataset,json.write(result));
     audit.recordAs(row.get("actor").toString(),row.get("actor_role").toString(),kind+"_COMPLETED",dataset,"Job "+row.get("id"));
    }
    Map<String,Object> summary=new HashMap<>();if(state.get("result") instanceof Map<?,?> result){result.forEach((k,v)->{if(!k.equals("scores"))summary.put(k.toString(),v);});}
    db.update("update jobs set status=?,progress=?,detail=?,result=? where id=?",status,state.get("progress"),Objects.toString(state.get("error"),Objects.toString(state.get("detail"),"")),json.write(summary),row.get("id"));
    if(status.equals("FAILED")){if(kind.equals("PREPROCESS"))db.update("update datasets set status='FAILED' where id=?",dataset);audit.recordAs(row.get("actor").toString(),row.get("actor_role").toString(),kind+"_FAILED",dataset,state.getOrDefault("error","Job failed").toString());}
   }catch(Exception e){db.update("update jobs set detail=? where id=?","Waiting for ML service / import: "+e.getMessage(),row.get("id"));}
  }
 }
}
