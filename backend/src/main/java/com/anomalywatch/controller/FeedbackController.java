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
@RestController @RequestMapping("/api/v1/feedback")
public class FeedbackController {
 private final SessionService sessions;private final JdbcTemplate db;public FeedbackController(SessionService s,JdbcTemplate d){sessions=s;db=d;}
 private String select(){return "select f.id,f.session_id as \"sessionId\",s.user_id as \"userId\",s.department,f.score,f.decision,f.comment,f.reason,f.reconsideration,f.revision,f.created_at as \"createdAt\",u.display_name as analyst,a.top_signal as \"topSignal\" from analyst_feedback f join behavioural_sessions s on f.session_id=s.id join users u on u.id=f.analyst_id left join anomaly_scores a on a.session_id=f.session_id and a.model_id=f.model_id ";}
 @PostMapping @PreAuthorize("hasAnyRole('ADMIN','ANALYST')") public Object decide(@Valid @RequestBody Requests.Feedback input,Principal principal){return sessions.decide(input,principal.getName());}
 @GetMapping public Object list(@RequestParam(defaultValue="")String decision,@RequestParam(defaultValue="desc")String direction,@RequestParam(defaultValue="0")int page,@RequestParam(defaultValue="50")int size){if(page<0||size<1||size>100)throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Invalid pagination");String where=decision.isBlank()?"":" where f.decision=?";List<Object> args=new ArrayList<>();if(!decision.isBlank())args.add(decision);var total=db.queryForObject("select count(*) from analyst_feedback f"+where,Long.class,args.toArray());args.add(size);args.add(page*size);return Map.of("items",db.queryForList(select()+where+" order by f.created_at "+("asc".equals(direction)?"asc":"desc")+" limit ? offset ?",args.toArray()),"total",total);}
 @GetMapping("/{id}") public Object get(@PathVariable UUID id){var rows=db.queryForList(select()+"where f.id=?",id);if(rows.isEmpty())throw new ResponseStatusException(HttpStatus.NOT_FOUND,"Feedback not found");return rows.getFirst();}
}
