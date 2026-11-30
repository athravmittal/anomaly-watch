package com.anomalywatch.service;
import com.anomalywatch.repository.*;
import com.anomalywatch.dto.Requests;
import org.springframework.stereotype.Service;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;
import static org.springframework.http.HttpStatus.*;
import java.util.*;
@Service
public class SessionService {
 private final JdbcTemplate db;private final Json json;private final AuditService audit;private final SessionRepository sessions;private final UserService users;
 public SessionService(JdbcTemplate d,Json j,AuditService a,SessionRepository s,UserService u){db=d;json=j;audit=a;sessions=s;users=u;}
 public String config(String key){return db.queryForObject("select value from configuration where key=?",String.class,key);}
 public void config(String key,String value){db.update("insert into configuration(key,value) values(?,?) on conflict(key) do update set value=excluded.value",key,value);}
 public String model(String model){if(model==null||model.isBlank())return config("active_model");if(!Set.of("lstm","transformer","hybrid").contains(model))throw new ResponseStatusException(BAD_REQUEST,"Unknown model");return model;}
 private String source(){return " from behavioural_sessions s left join lateral (select a.* from anomaly_scores a join model_versions m on m.id=a.model_id where a.session_id=s.id and a.architecture=? order by m.trained_at desc,a.model_id desc limit 1) a on true ";}
 private String fields(){return "select s.id, s.user_id as \"userId\",s.department,s.started_at as \"startedAt\",s.ended_at as \"endedAt\",s.status,s.dataset_id as \"datasetId\",a.score,a.top_signal as \"topSignal\",a.explanation,a.model_id as \"versionId\",a.architecture ";}
 public Map<String,Object> page(String model,Double threshold,String status,String search,int page,int size,String sort,String direction,String from,String to,String user){
  if(page<0||size<1||size>100)throw new ResponseStatusException(BAD_REQUEST,"Invalid pagination");
  if(threshold!=null&&(threshold<0||threshold>1))throw new ResponseStatusException(BAD_REQUEST,"Threshold must be between 0 and 1");
  List<Object> args=new ArrayList<>(List.of(model(model),config("active_dataset")));
  String where=" where s.dataset_id=?";
  if(threshold!=null){where+=" and a.score>=?";args.add(threshold);}
  if(status!=null&&!status.isBlank()&&!status.equals("ALL")){if(!Set.of("PENDING","CONFIRMED","DISMISSED").contains(status))throw new ResponseStatusException(BAD_REQUEST,"Invalid status");where+=" and s.status=?";args.add(status);}
  if(search!=null&&!search.isBlank()){where+=" and (s.id ilike ? or s.user_id ilike ?)";args.add("%"+search+"%");args.add("%"+search+"%");}
  if(user!=null&&!user.isBlank()){where+=" and s.user_id=?";args.add(user);}
  if(from!=null&&!from.isBlank()){where+=" and s.started_at>=?::date";args.add(java.time.LocalDate.parse(from).toString());}
  if(to!=null&&!to.isBlank()){where+=" and s.started_at<(?::date+interval '1 day')";args.add(java.time.LocalDate.parse(to).toString());}
  long total=db.queryForObject("select count(*)"+source()+where,Long.class,args.toArray());
  String order=switch(sort==null?"score":sort){case "date"->"s.started_at";case "id"->"s.id";case "score"->"a.score";default->throw new ResponseStatusException(BAD_REQUEST,"Unknown sort column");};
  String dir="asc".equalsIgnoreCase(direction)?"asc":"desc";
  args.add(size);args.add(page*size);
  var rows=db.queryForList(fields()+source()+where+" order by "+order+" "+dir+" nulls last,s.id limit ? offset ?",args.toArray());
  return Map.of("items",rows,"total",total,"page",page,"size",size);
 }
 public Map<String,Object> detail(String id,String model,boolean log){
  var rows=db.queryForList(fields()+source()+" where s.id=?",model(model),id);
  if(rows.isEmpty())throw new ResponseStatusException(NOT_FOUND,"Session not found");
  var result=rows.getFirst();var eventRows=db.queryForList("select timestamp,type,resource,description,metadata from session_events where session_id=? order by position",id);
  var evidence=db.queryForList("select evidence from anomaly_scores where session_id=? and model_id=?",id,result.get("versionId"));
  Map<String,Object> full=evidence.isEmpty()?Map.of():json.object((String)evidence.getFirst().get("evidence"));
  @SuppressWarnings("unchecked") List<Map<String,Object>> weights=(List<Map<String,Object>>)full.getOrDefault("events",List.of());
  for(int i=0;i<eventRows.size();i++){var row=eventRows.get(i);row.put("metadata",json.object((String)row.get("metadata")));if(i<weights.size())row.putAll(weights.get(i));}
  result.put("events",eventRows);result.put("featureContributions",full.getOrDefault("featureContributions",List.of()));
  result.put("mode",db.queryForObject("select mode from datasets where id=?",String.class,result.get("datasetId")));
  if(log)audit.record("SESSION_OPENED",id,"Viewed session evidence");
  return result;
 }
 public Map<String,Object> statistics(String model,double threshold){
  if(threshold<0||threshold>1)throw new ResponseStatusException(BAD_REQUEST,"Invalid threshold");
  String sql="select count(*) as \"scanned\",count(a.score) as \"scored\",count(*) filter(where a.score>=?) as \"flagged\",count(*) filter(where a.score>=? and s.status='PENDING') as \"pending\",count(*) filter(where a.score>=? and s.status='CONFIRMED') as \"confirmed\",count(*) filter(where a.score>=? and s.status='DISMISSED') as \"dismissed\",count(*) filter(where s.ground_truth=0 and a.score is not null) as \"labelledNormals\",count(*) filter(where s.ground_truth=0 and a.score>=?) as \"falsePositives\""+source()+" where s.dataset_id=?";
  var result=db.queryForMap(sql,threshold,threshold,threshold,threshold,threshold,model(model),config("active_dataset"));
  long normals=((Number)result.get("labelledNormals")).longValue();result.put("fpr",normals==0?null:((Number)result.get("falsePositives")).doubleValue()/normals);
  result.put("fprDefinition","FP / (FP + TN) among ground-truth normal scored sessions in the current dataset at this threshold. Analyst dismissals are separate.");
  result.put("dataset",db.queryForMap("select id,name,mode,status from datasets where id=?",config("active_dataset")));return result;
 }
 @Transactional public Map<String,Object> decide(Requests.Feedback request,String analyst){
  var session=sessions.lockById(request.sessionId()).orElseThrow(()->new ResponseStatusException(NOT_FOUND,"Session not found"));
  if(!session.status.equals("PENDING")&&!request.reconsider())throw new ResponseStatusException(CONFLICT,"This session has already been reviewed. Use explicit reconsideration with a reason.");
  if(request.reconsider()&&(request.reason()==null||request.reason().isBlank()))throw new ResponseStatusException(BAD_REQUEST,"Reconsideration requires a reason");
  var scores=db.queryForList("select a.score,a.model_id from anomaly_scores a join model_versions m on a.model_id=m.id where session_id=? and a.architecture=? order by m.trained_at desc limit 1",session.id,model(request.model()));
  if(scores.isEmpty())throw new ResponseStatusException(CONFLICT,"Train and score this session before recording a decision");
  session.status=request.decision();sessions.saveAndFlush(session);UUID id=UUID.randomUUID();var score=scores.getFirst();
  db.update("insert into analyst_feedback(id,session_id,analyst_id,decision,score,model_id,comment,reconsideration,reason,revision) values(?,?,?,?,?,?,?,?,?,?)",id,session.id,users.byName(analyst).id,request.decision(),score.get("score"),score.get("model_id"),request.comment()==null?"":request.comment(),request.reconsider(),request.reason()==null?"":request.reason(),session.revision);
  audit.record("SESSION_"+request.decision(),session.id,request.reconsider()?"Reconsidered: "+request.reason():"Analyst decision recorded");
  return Map.of("id",id,"sessionId",session.id,"status",session.status,"message","Decision saved");
 }
}
