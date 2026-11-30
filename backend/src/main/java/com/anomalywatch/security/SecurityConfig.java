package com.anomalywatch.security;
import com.anomalywatch.repository.UserRepository;
import jakarta.servlet.http.Cookie;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.*;
import org.springframework.security.config.annotation.method.configuration.EnableMethodSecurity;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.oauth2.jwt.*;
import org.springframework.security.oauth2.core.*;
import org.springframework.security.oauth2.jose.jws.MacAlgorithm;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.web.cors.*;
import com.nimbusds.jose.jwk.source.ImmutableSecret;
import javax.crypto.spec.SecretKeySpec;
import java.nio.charset.StandardCharsets;
import java.util.*;
@Configuration @EnableMethodSecurity
public class SecurityConfig {
 @Bean PasswordEncoder passwords(){return new BCryptPasswordEncoder(12);}
 @Bean JwtEncoder encoder(@Value("${app.jwt-secret}")String secret){return new NimbusJwtEncoder(new ImmutableSecret<>(key(secret)));}
 private SecretKeySpec key(String secret){if(secret.length()<32)throw new IllegalArgumentException("JWT_SECRET must contain at least 32 characters");return new SecretKeySpec(secret.getBytes(StandardCharsets.UTF_8),"HmacSHA256");}
 @Bean JwtDecoder decoder(@Value("${app.jwt-secret}")String secret,JdbcTemplate db,UserRepository users){
  NimbusJwtDecoder decoder=NimbusJwtDecoder.withSecretKey(key(secret)).macAlgorithm(MacAlgorithm.HS256).build();
  decoder.setJwtValidator(new DelegatingOAuth2TokenValidator<>(JwtValidators.createDefaultWithIssuer("anomaly-watch"),jwt->{
   boolean revoked=Boolean.TRUE.equals(db.queryForObject("select exists(select 1 from revoked_tokens where jti=?)",Boolean.class,jwt.getId()));
   boolean enabled=users.findByUsername(jwt.getSubject()).map(u->u.enabled).orElse(false);
   return revoked||!enabled?OAuth2TokenValidatorResult.failure(new OAuth2Error("invalid_token","Token revoked or user disabled",null)):OAuth2TokenValidatorResult.success();
  }));return decoder;
 }
 @Bean SecurityFilterChain security(HttpSecurity http,JwtDecoder decoder,UserRepository users,@Value("${app.frontend-origin}")String origin) throws Exception {
  return http.csrf(c->c.disable()).cors(c->c.configurationSource(request->{var cors=new CorsConfiguration();cors.setAllowedOrigins(List.of(origin));cors.setAllowedMethods(List.of("GET","POST","PUT","DELETE","OPTIONS"));cors.setAllowedHeaders(List.of("Content-Type","Authorization","X-Requested-With"));cors.setAllowCredentials(true);return cors;}))
   .sessionManagement(s->s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
   .authorizeHttpRequests(a->a.requestMatchers("/api/v1/auth/login","/actuator/health","/v3/api-docs/**","/swagger-ui/**","/swagger-ui.html").permitAll().anyRequest().authenticated())
   .oauth2ResourceServer(o->o.bearerTokenResolver(request->{
    String header=request.getHeader("Authorization");if(header!=null&&header.startsWith("Bearer "))return header.substring(7);
    if(request.getCookies()!=null)for(Cookie cookie:request.getCookies())if(cookie.getName().equals("AW_TOKEN")){
     if(!Set.of("GET","HEAD","OPTIONS").contains(request.getMethod())&&!"AnomalyWatch".equals(request.getHeader("X-Requested-With")))return null;
     String from=request.getHeader("Origin");if(from!=null&&!from.equals(origin))return null;
     return cookie.getValue();
    }return null;
   }).jwt(j->j.decoder(decoder).jwtAuthenticationConverter(jwt->{var user=users.findByUsername(jwt.getSubject()).orElseThrow();return new JwtAuthenticationToken(jwt,user.roles.stream().map(r->new SimpleGrantedAuthority("ROLE_"+r)).toList(),user.username);})))
   .build();
 }
}
