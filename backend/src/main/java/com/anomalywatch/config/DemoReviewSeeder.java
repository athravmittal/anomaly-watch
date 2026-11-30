package com.anomalywatch.config;
import com.anomalywatch.dto.Requests;
import com.anomalywatch.service.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
@Component
public class DemoReviewSeeder {
 private final boolean demo;private final JdbcTemplate db;private final SessionService sessions;private final AuditService audit;
 public DemoReviewSeeder(@Value("${app.demo-mode}")boolean demo,JdbcTemplate db,SessionService sessions,AuditService audit){this.demo=demo;this.db=db;this.sessions=sessions;this.audit=audit;}
 @Scheduled(fixedDelay=5000) public void seed(){
  if(!demo||db.queryForObject("select count(*) from configuration where key='demo_reviews_seeded'",Long.class)>0||db.queryForObject("select count(*) from users where username='analyst'",Long.class)==0)return;
  if(db.queryForObject("select count(*) from anomaly_scores where session_id in ('S-20301','S-20274') and architecture='hybrid'",Long.class)<2)return;
  for(String id:new String[]{"S-20301","S-20274"})if("PENDING".equals(db.queryForObject("select status from behavioural_sessions where id=?",String.class,id)))sessions.decide(new Requests.Feedback(id,id.equals("S-20301")?"CONFIRMED":"DISMISSED","Illustrative seeded demo review; not a real analyst conclusion.",false,null,"hybrid"),"analyst");
  sessions.config("demo_reviews_seeded","true");audit.recordAs("Demo fixture","SYSTEM","DEMO_FEEDBACK_SEEDED","demo","Two illustrative review records created; no security enforcement");
 }
}
