package com.anomalywatch.client;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;
import java.util.*;
@Component
public class MlClient {
 private final RestClient client;
 public MlClient(@Value("${app.ml-url}")String url,@Value("${app.ml-key}")String key){var f=new SimpleClientHttpRequestFactory();f.setConnectTimeout(5000);f.setReadTimeout(120000);client=RestClient.builder().baseUrl(url).defaultHeader("X-Service-Key",key).requestFactory(f).build();}
 @SuppressWarnings("unchecked") public Map<String,Object> get(String path){try{return client.get().uri(path).retrieve().body(Map.class);}catch(Exception e){throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,"ML service unavailable or request failed");}}
 @SuppressWarnings("unchecked") public Map<String,Object> post(String path,Object body){try{return client.post().uri(path).body(body).retrieve().body(Map.class);}catch(org.springframework.web.client.RestClientResponseException e){if(e.getStatusCode().is4xxClientError())throw new ResponseStatusException(HttpStatus.UNPROCESSABLE_ENTITY,"ML request rejected: "+e.getResponseBodyAsString());throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,"ML service failed");}catch(Exception e){throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,"ML service unavailable; retry when healthy");}}
}
