package com.anomalywatch.controller;
import com.anomalywatch.service.*;
import com.anomalywatch.dto.Requests;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.*;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;
import java.security.Principal;
import java.util.*;
@RestController @RequestMapping("/api/v1") @PreAuthorize("hasRole('ADMIN')")
public class AdminController {
 private final UserService users;private final SessionService sessions;private final AuditService audit;private final JdbcTemplate db;
 public AdminController(UserService u,SessionService s,AuditService a,JdbcTemplate d){users=u;sessions=s;audit=a;db=d;}
 @GetMapping("/users")public Object users(){return Map.of("items",users.list());}
 @GetMapping("/users/{id}")public Object user(@PathVariable UUID id){return users.get(id);}
 @PostMapping("/users")public Object create(@Valid @RequestBody Requests.User input){return users.save(null,input);}
 @PutMapping("/users/{id}")public Object update(@PathVariable UUID id,@Valid @RequestBody Requests.User input){return users.save(id,input);}
 @DeleteMapping("/users/{id}")public Object delete(@PathVariable UUID id,Principal principal){users.disable(id,principal.getName());return Map.of("message","User disabled");}
 @GetMapping("/configuration")public Object config(){return Map.of("inactivityMinutes",Integer.parseInt(sessions.config("inactivity_minutes")),"timezone",sessions.config("source_timezone"));}
 @PutMapping("/configuration")public Object config(@Valid @RequestBody Requests.Config input){java.time.ZoneId.of(input.timezone());sessions.config("inactivity_minutes",Integer.toString(input.inactivityMinutes()));sessions.config("source_timezone",input.timezone());audit.record("CONFIGURATION_CHANGED","sessionization","Inactivity window / source timezone changed");return config();}
 @GetMapping("/audit")public Object logs(@RequestParam(defaultValue="")String actor,@RequestParam(defaultValue="")String action,@RequestParam(defaultValue="")String from,@RequestParam(defaultValue="")String to,@RequestParam(defaultValue="desc")String direction,@RequestParam(defaultValue="0")int page,@RequestParam(defaultValue="50")int size){
  if(page<0||size<1||size>100)throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Invalid pagination");
  String where=" where actor ilike ? and action ilike ?";List<Object> args=new ArrayList<>(List.of("%"+actor+"%","%"+action+"%"));
  if(!from.isBlank()){where+=" and timestamp>=?::date";args.add(java.time.LocalDate.parse(from).toString());}if(!to.isBlank()){where+=" and timestamp<(?::date+interval '1 day')";args.add(java.time.LocalDate.parse(to).toString());}
  long total=db.queryForObject("select count(*) from audit_logs"+where,Long.class,args.toArray());args.add(size);args.add(page*size);
  return Map.of("items",db.queryForList("select id,timestamp,actor,actor_role as \"actorRole\",action,entity,details from audit_logs"+where+" order by timestamp "+("asc".equals(direction)?"asc":"desc")+" limit ? offset ?",args.toArray()),"total",total);
 }
 @GetMapping("/audit/{id}")public Object audit(@PathVariable UUID id){var rows=db.queryForList("select * from audit_logs where id=?",id);if(rows.isEmpty())throw new ResponseStatusException(HttpStatus.NOT_FOUND,"Audit entry not found");return rows.getFirst();}
}
