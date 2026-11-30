package com.anomalywatch.service;
import com.anomalywatch.entity.AppUser;
import com.anomalywatch.repository.UserRepository;
import com.anomalywatch.dto.Requests;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;
import static org.springframework.http.HttpStatus.*;
import java.util.*;
@Service
public class UserService {
 private final UserRepository users;private final PasswordEncoder passwords;private final AuditService audit;
 public UserService(UserRepository u,PasswordEncoder p,AuditService a){users=u;passwords=p;audit=a;}
 public Map<String,Object> safe(AppUser u){return Map.of("id",u.id,"username",u.username,"displayName",u.displayName,"roles",u.roles,"enabled",u.enabled);}
 public AppUser byName(String name){return users.findByUsername(name).orElseThrow(()->new ResponseStatusException(NOT_FOUND,"User not found"));}
 public List<?> list(){return users.findAll().stream().map(this::safe).toList();}
 public Map<String,Object> get(UUID id){return safe(users.findById(id).orElseThrow(()->new ResponseStatusException(NOT_FOUND,"User not found")));}
 @Transactional public Map<String,Object> save(UUID id,Requests.User input){
  AppUser u=id==null?new AppUser():users.findById(id).orElseThrow(()->new ResponseStatusException(NOT_FOUND,"User not found"));
  if(id==null){if(input.password()==null)throw new ResponseStatusException(BAD_REQUEST,"Password is required");u.id=UUID.randomUUID();}
  if(input.password()!=null)u.passwordHash=passwords.encode(input.password());
  u.username=input.username();u.displayName=input.displayName();u.roles=new HashSet<>(input.roles());u.enabled=input.enabled()==null||input.enabled();
  users.saveAndFlush(u);audit.record("PERMISSIONS_UPDATED",u.id.toString(),"User profile and roles updated");return safe(u);
 }
 @Transactional public void disable(UUID id,String caller){var u=users.findById(id).orElseThrow(()->new ResponseStatusException(NOT_FOUND,"User not found"));if(u.username.equals(caller))throw new ResponseStatusException(CONFLICT,"You cannot disable your current account");u.enabled=false;users.save(u);audit.record("USER_DISABLED",id.toString(),"Account disabled; historical feedback retained");}
}
