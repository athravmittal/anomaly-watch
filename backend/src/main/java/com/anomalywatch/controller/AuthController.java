package com.anomalywatch.controller;
import com.anomalywatch.dto.Requests;
import com.anomalywatch.service.*;
import jakarta.validation.Valid;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.oauth2.jwt.*;
import org.springframework.security.oauth2.jose.jws.MacAlgorithm;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import java.time.*;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
@RestController @RequestMapping("/api/v1/auth")
public class AuthController {
 private final UserService users;private final PasswordEncoder passwords;private final JwtEncoder encoder;private final AuditService audit;private final JdbcTemplate db;private final boolean secure;
 private final Map<String,List<Instant>> attempts=new ConcurrentHashMap<>();
 public AuthController(UserService u,PasswordEncoder p,JwtEncoder e,AuditService a,JdbcTemplate db,@Value("${app.cookie-secure}")boolean secure){users=u;passwords=p;encoder=e;audit=a;this.db=db;this.secure=secure;}
 private String cookie(String value,int seconds){return ResponseCookie.from("AW_TOKEN",value).httpOnly(true).secure(secure).sameSite("Strict").path("/api").maxAge(seconds).build().toString();}
 @PostMapping("/login") public ResponseEntity<?> login(@Valid @RequestBody Requests.Login input,HttpServletRequest request){
  String ip=request.getRemoteAddr();var list=attempts.computeIfAbsent(ip,k->Collections.synchronizedList(new ArrayList<>()));
  synchronized(list){list.removeIf(t->t.isBefore(Instant.now().minusSeconds(60)));if(list.size()>=10)throw new ResponseStatusException(HttpStatus.TOO_MANY_REQUESTS,"Too many login attempts; try again in one minute");list.add(Instant.now());}
  com.anomalywatch.entity.AppUser u;try{u=users.byName(input.username());}catch(ResponseStatusException e){passwords.matches(input.password(),"$2a$12$YwgBrXAZEGf1PrmsBeArx.2t4Rxl2FTFS9kCrOotWjki4NIBr8M6e");throw new ResponseStatusException(HttpStatus.UNAUTHORIZED,"Invalid username or password");}
  if(!u.enabled||!passwords.matches(input.password(),u.passwordHash))throw new ResponseStatusException(HttpStatus.UNAUTHORIZED,"Invalid username or password");
  Instant now=Instant.now();var claims=JwtClaimsSet.builder().issuer("anomaly-watch").subject(u.username).id(UUID.randomUUID().toString()).issuedAt(now).expiresAt(now.plusSeconds(3600)).claim("roles",u.roles).build();
  String token=encoder.encode(JwtEncoderParameters.from(JwsHeader.with(MacAlgorithm.HS256).build(),claims)).getTokenValue();audit.recordAs(u.username,u.roles.toString(),"LOGIN",u.id.toString(),"Authenticated");
  return ResponseEntity.ok().header(HttpHeaders.SET_COOKIE,cookie(token,3600)).body(Map.of("token",token,"expiresIn",3600,"user",users.safe(u)));
 }
 @GetMapping("/me") public Object me(@AuthenticationPrincipal Jwt jwt){return users.safe(users.byName(jwt.getSubject()));}
 @PostMapping("/logout") public ResponseEntity<?> logout(@AuthenticationPrincipal Jwt jwt){db.update("insert into revoked_tokens(jti,expires_at) values(?,?) on conflict do nothing",jwt.getId(),java.sql.Timestamp.from(jwt.getExpiresAt()));audit.record("LOGOUT",jwt.getSubject(),"Token revoked");return ResponseEntity.ok().header(HttpHeaders.SET_COOKIE,cookie("",0)).body(Map.of("message","Signed out"));}
}
