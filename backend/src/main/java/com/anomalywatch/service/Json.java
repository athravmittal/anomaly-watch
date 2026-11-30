package com.anomalywatch.service;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Component;
import java.util.*;
@Component
public class Json {
 private final ObjectMapper mapper;
 public Json(ObjectMapper mapper){this.mapper=mapper;}
 public String write(Object value){try{return mapper.writeValueAsString(value);}catch(Exception e){throw new IllegalArgumentException("Unable to encode data",e);}}
 @SuppressWarnings("unchecked") public Map<String,Object> object(String value){try{return mapper.readValue(value,LinkedHashMap.class);}catch(Exception e){throw new IllegalArgumentException("Invalid stored JSON",e);}}
 @SuppressWarnings("unchecked") public List<Map<String,Object>> list(String value){try{return mapper.readValue(value,List.class);}catch(Exception e){throw new IllegalArgumentException("Invalid JSON array",e);}}
}
