package com.anomalywatch.service;
import org.springframework.stereotype.Service;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.transaction.annotation.Transactional;
import static org.springframework.http.HttpStatus.*;
import java.nio.file.*;
import java.util.*;
@Service
public class DatasetService {
 private final Path root;private final JdbcTemplate db;private final Json json;private final AuditService audit;private final JobService jobs;private final SessionService sessions;
 public DatasetService(@Value("${app.data-dir}")String dir,JdbcTemplate d,Json j,AuditService a,JobService jobs,SessionService s){root=Path.of(dir).toAbsolutePath().normalize().resolve("raw");db=d;json=j;audit=a;this.jobs=jobs;sessions=s;}
 public Map<String,Object> get(String id){var rows=db.queryForList("select * from datasets where id=?",id);if(rows.isEmpty())throw new ResponseStatusException(NOT_FOUND,"Dataset not found");var row=rows.getFirst();row.put("files",json.list((String)row.get("files")));row.put("report",json.object((String)row.get("report")));return row;}
 public List<?> list(){return db.queryForList("select id,name,mode,status,created_at as \"createdAt\" from datasets order by created_at desc");}
 @Transactional public Map<String,Object> upload(MultipartFile[] files,String name) throws Exception {
  if(files.length==0||files.length>20)throw new ResponseStatusException(BAD_REQUEST,"Upload between 1 and 20 CSV files");
  String id=UUID.randomUUID().toString();Path folder=root.resolve(id);Files.createDirectories(folder);List<Map<String,Object>> stored=new ArrayList<>();Set<String> names=new HashSet<>();
  for(var file:files){String filename=Path.of(Objects.requireNonNullElse(file.getOriginalFilename(),"file.csv")).getFileName().toString();if(!filename.matches("[A-Za-z0-9_. -]+\\.csv")||!names.add(filename.toLowerCase())||file.isEmpty())throw new ResponseStatusException(BAD_REQUEST,"Use nonempty CSV files with unique safe filenames");file.transferTo(folder.resolve(filename));stored.add(Map.of("name",filename,"path",id+"/"+filename,"bytes",file.getSize()));}
  db.update("insert into datasets(id,name,mode,status,files) values(?,?,'UPLOADED','UPLOADED',?)",id,name==null||name.isBlank()?"CERT upload":name.substring(0,Math.min(200,name.length())),json.write(stored));
  for(var file:stored)db.update("insert into raw_log_metadata(id,dataset_id,filename,storage_path,bytes) values(?,?,?,?,?)",UUID.randomUUID(),id,file.get("name"),file.get("path"),file.get("bytes"));
  audit.record("DATASET_UPLOADED",id,"Uploaded "+stored.size()+" CSV files");return get(id);
 }
 @Transactional public Map<String,Object> process(String id,Map<String,Object> options){
  var dataset=get(id);if(!dataset.get("status").equals("UPLOADED")&&!dataset.get("status").equals("FAILED"))throw new ResponseStatusException(CONFLICT,"Dataset has already been processed or is processing");
  @SuppressWarnings("unchecked") var files=(List<Map<String,Object>>)dataset.get("files");
  var body=new HashMap<String,Object>();body.put("files",files.stream().map(f->f.get("path")).toList());body.put("inactivityMinutes",Integer.parseInt(sessions.config("inactivity_minutes")));body.put("timezone",sessions.config("source_timezone"));if(options.containsKey("fieldMap"))body.put("fieldMap",options.get("fieldMap"));
  if(db.update("update datasets set status='PROCESSING' where id=? and status in ('UPLOADED','FAILED')",id)!=1)throw new ResponseStatusException(CONFLICT,"Dataset is already processing");
  return jobs.start("PREPROCESS",id,"/ml/preprocess",body);
 }
 public void select(String id){var dataset=get(id);if(!dataset.get("status").equals("PROCESSED"))throw new ResponseStatusException(CONFLICT,"Process the dataset before selecting it");sessions.config("active_dataset",id);audit.record("DATASET_SELECTED",id,"Active dataset selected");}
 public Object processing(String id){var rows=db.queryForList("select id from jobs where kind='PREPROCESS' and dataset_id=? order by created_at desc limit 1",id);return rows.isEmpty()?Map.of("status",get(id).get("status")):jobs.get((UUID)rows.getFirst().get("id"));}
}
