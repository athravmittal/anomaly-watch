package com.anomalywatch.service;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Service;
import java.util.UUID;
@Service
public class AuditService {
 private final JdbcTemplate db;
 public AuditService(JdbcTemplate db){this.db=db;}
 public void record(String action,String entity,String details){
  var auth=SecurityContextHolder.getContext().getAuthentication();
  recordAs(auth==null?"System":auth.getName(),auth==null?"SYSTEM":auth.getAuthorities().toString(),action,entity,details);
 }
 public void recordAs(String actor,String role,String action,String entity,String details){db.update("insert into audit_logs(id,actor,actor_role,action,entity,details) values(?,?,?,?,?,?)",UUID.randomUUID(),actor,role,action,entity,details);}
}
