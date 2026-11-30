package com.anomalywatch.service;
import org.springframework.stereotype.Service;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.server.ResponseStatusException;
import static org.springframework.http.HttpStatus.*;
import java.util.*;
@Service
public class ModelService {
 private final JdbcTemplate db;private final Json json;private final SessionService sessions;private final AuditService audit;
 public ModelService(JdbcTemplate d,Json j,SessionService s,AuditService a){db=d;json=j;sessions=s;audit=a;}
 public List<?> versions(){return db.queryForList("select metadata from model_versions where dataset_id=? order by trained_at desc",sessions.config("active_dataset")).stream().map(r->json.object((String)r.get("metadata"))).toList();}
 public List<?> comparison(){List<Map<String,Object>> result=new ArrayList<>();for(String arch:List.of("lstm","transformer","hybrid")){var rows=db.queryForList("select metadata from model_versions where dataset_id=? and architecture=? order by trained_at desc limit 1",sessions.config("active_dataset"),arch);result.add(rows.isEmpty()?Map.of("architecture",arch,"status","NOT TRAINED","name",switch(arch){case "lstm"->"LSTM / GRU Autoencoder";case "transformer"->"Transformer Autoencoder";default->"Hybrid LSTM + Attention";}):json.object((String)rows.getFirst().get("metadata")));}return result;}
 public Map<String,Object> active(){return Map.of("model",sessions.config("active_model"),"datasetId",sessions.config("active_dataset"));}
 public Object select(String model){sessions.model(model);sessions.config("active_model",model);audit.record("MODEL_SWITCHED",model,"Active architecture changed; subsequent inference uses this model");return active();}
 public Object metrics(UUID id){var rows=db.queryForList("select metrics from model_evaluations where model_id=?",id);if(rows.isEmpty())throw new ResponseStatusException(NOT_FOUND,"Model version not found");return json.object((String)rows.getFirst().get("metrics"));}
}
