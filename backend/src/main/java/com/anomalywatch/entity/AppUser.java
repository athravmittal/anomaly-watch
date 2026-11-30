package com.anomalywatch.entity;
import jakarta.persistence.*;
import java.util.*;
@Entity @Table(name="users")
public class AppUser {
 @Id public UUID id;
 public String username;
 @Column(name="display_name") public String displayName;
 @Column(name="password_hash") public String passwordHash;
 public boolean enabled=true;
 @ElementCollection(fetch=FetchType.EAGER) @CollectionTable(name="user_roles",joinColumns=@JoinColumn(name="user_id")) @Column(name="role")
 public Set<String> roles=new HashSet<>();
 public AppUser(){}
}
