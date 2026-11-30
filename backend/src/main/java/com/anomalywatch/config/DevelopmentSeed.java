package com.anomalywatch.config;
import com.anomalywatch.entity.AppUser;
import com.anomalywatch.repository.UserRepository;
import com.anomalywatch.service.*;
import org.springframework.boot.ApplicationRunner;
import org.springframework.context.annotation.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.crypto.password.PasswordEncoder;
import java.util.*;
@Configuration
public class DevelopmentSeed {
 @Bean ApplicationRunner seed(UserRepository users,PasswordEncoder passwords,JdbcTemplate db,ImportService imports,JobService jobs,AuditService audit,@Value("${app.demo-mode}")boolean demo,@Value("${app.seed-password}")String password){return args->{
  if(!password.isBlank()){
   if(password.length()<12)throw new IllegalArgumentException("DEV_SEED_PASSWORD must have at least 12 characters");
   for(String username:List.of("admin","analyst","engineer")){
    var existing=users.findByUsername(username);
    if(existing.isEmpty()){
     var u=new AppUser();u.id=UUID.randomUUID();u.username=username;u.displayName=switch(username){case "admin"->"System Admin";case "analyst"->"Security Analyst";default->"ML Engineer";};u.passwordHash=passwords.encode(password);u.roles=new HashSet<>(username.equals("admin")?Set.of("ADMIN","ANALYST","ML_ENGINEER"):Set.of(username.equals("analyst")?"ANALYST":"ML_ENGINEER"));users.save(u);
    }else{
     var u=existing.get();u.passwordHash=passwords.encode(password);users.save(u);
    }
   }
  }
  if(demo){db.update("insert into datasets(id,name,mode,status) values('demo','Synthetic demonstration','DEMO','UPLOADED') on conflict do nothing");
   if(db.queryForObject("select count(*) from behavioural_sessions where dataset_id='demo'",Long.class)==0){imports.sessions("demo");audit.recordAs("Backend","SYSTEM","DATASET_PROCESSED","demo","Deterministic synthetic events imported");}
   if(db.queryForObject("select count(*) from model_versions where dataset_id='demo'",Long.class)==0&&db.queryForObject("select count(*) from jobs where dataset_id='demo' and kind='TRAIN' and status in ('QUEUED','RUNNING')",Long.class)==0)jobs.start("TRAIN","demo","/ml/train",Map.of("epochs",8));
  }
 };}
}
