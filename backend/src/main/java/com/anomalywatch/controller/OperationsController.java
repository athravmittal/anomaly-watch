package com.anomalywatch.controller;
import com.anomalywatch.service.*;
import com.anomalywatch.dto.Requests;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.*;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import java.util.*;
@RestController @RequestMapping("/api/v1")
public class OperationsController {
 private final DatasetService datasets;private final ModelService models;private final JobService jobs;private final SessionService sessions;private final JdbcTemplate db;private final Json json;
 public OperationsController(DatasetService d,ModelService m,JobService j,SessionService s,JdbcTemplate db,Json json){datasets=d;models=m;jobs=j;sessions=s;this.db=db;this.json=json;}
 @GetMapping("/datasets")public Object datasets(){return Map.of("items",datasets.list());}
 @PutMapping("/datasets/active") @PreAuthorize("hasAnyRole('ADMIN','ML_ENGINEER')") public Object selectDataset(@RequestBody Map<String,String> input){datasets.select(input.get("datasetId"));return models.active();}
 @GetMapping("/datasets/{id}")public Object dataset(@PathVariable String id){return datasets.get(id);}
 @PostMapping(value="/datasets/upload",consumes="multipart/form-data") @PreAuthorize("hasAnyRole('ADMIN','ML_ENGINEER')") public Object upload(@RequestParam MultipartFile[] files,@RequestParam(required=false)String name)throws Exception{return datasets.upload(files,name);}
 @PostMapping("/datasets/{id}/process") @PreAuthorize("hasAnyRole('ADMIN','ML_ENGINEER')")public Object process(@PathVariable String id,@RequestBody(required=false)Map<String,Object> options){return datasets.process(id,options==null?Map.of():options);}
 @GetMapping("/datasets/{id}/processing-status")public Object processing(@PathVariable String id){return datasets.processing(id);}
 @GetMapping("/models")public Object models(){return Map.of("models",models.versions());}
 @GetMapping("/models/comparison")public Object comparison(){return Map.of("models",models.comparison());}
 @GetMapping("/models/active")public Object active(){return models.active();}
 @PutMapping("/models/active") @PreAuthorize("hasAnyRole('ADMIN','ML_ENGINEER')")public Object active(@Valid @RequestBody Requests.Model input){return models.select(input.model());}
 @PostMapping("/models/train") @ResponseStatus(HttpStatus.ACCEPTED) @PreAuthorize("hasAnyRole('ADMIN','ML_ENGINEER')")public Object train(@RequestBody Map<String,Object> input){return jobs.start("TRAIN",sessions.config("active_dataset"),"/ml/train",input);}
 @GetMapping("/models/train/{jobId}")public Object job(@PathVariable UUID jobId){return jobs.get(jobId);}
 @GetMapping("/models/{id}/metrics")public Object metrics(@PathVariable UUID id){return models.metrics(id);}
 @PostMapping("/detection/score") @PreAuthorize("hasAnyRole('ADMIN','ML_ENGINEER')")public Object score(){return jobs.start("SCORE",sessions.config("active_dataset"),"/ml/score-job",Map.of("architecture",sessions.config("active_model")));}
 @GetMapping("/detection/status")public Object status(){return jobs.latest("SCORE");}
 @PostMapping("/experiments") @ResponseStatus(HttpStatus.ACCEPTED) @PreAuthorize("hasAnyRole('ADMIN','ML_ENGINEER')")public Object experiment(@RequestBody Map<String,Object> input){return jobs.start("TRANSFER",sessions.config("active_dataset"),"/ml/transfer-learning/experiment",input);}
 @GetMapping("/experiments") public Object experiments(){return Map.of("experiments",db.queryForList("select result from transfer_learning_experiments order by created_at desc").stream().map(r->json.object((String)r.get("result"))).toList());}
}
