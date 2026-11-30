package com.anomalywatch.exception;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.*;
import java.time.Instant;
import java.util.Map;
@RestControllerAdvice
public class ApiErrors {
 private ResponseEntity<?> error(int status,String message){return ResponseEntity.status(status).body(Map.of("message",message,"timestamp",Instant.now().toString()));}
 @ExceptionHandler(ResponseStatusException.class) ResponseEntity<?> status(ResponseStatusException e){return error(e.getStatusCode().value(),e.getReason()==null?"Request failed":e.getReason());}
 @ExceptionHandler(MethodArgumentNotValidException.class) ResponseEntity<?> validation(MethodArgumentNotValidException e){return error(400,e.getBindingResult().getFieldErrors().stream().map(f->f.getField()+": "+f.getDefaultMessage()).findFirst().orElse("Invalid request"));}
 @ExceptionHandler({IllegalArgumentException.class,org.springframework.web.method.annotation.MethodArgumentTypeMismatchException.class,org.springframework.http.converter.HttpMessageNotReadableException.class,org.springframework.web.bind.MissingServletRequestParameterException.class}) ResponseEntity<?> bad(Exception e){return error(400,"Invalid request: "+e.getMessage());}
 @ExceptionHandler(org.springframework.security.access.AccessDeniedException.class) ResponseEntity<?> forbidden(Exception e){return error(403,"Your role does not allow this action");}
 @ExceptionHandler(org.springframework.dao.DataIntegrityViolationException.class) ResponseEntity<?> conflict(Exception e){return error(409,"The requested change conflicts with an existing record");}
 @ExceptionHandler(org.springframework.web.multipart.MaxUploadSizeExceededException.class) ResponseEntity<?> large(Exception e){return error(413,"Upload exceeds configured size limit");}
 @ExceptionHandler(org.springframework.web.HttpRequestMethodNotSupportedException.class) ResponseEntity<?> method(Exception e){return error(405,"HTTP method is not supported for this endpoint");}
 @ExceptionHandler(org.springframework.web.HttpMediaTypeNotSupportedException.class) ResponseEntity<?> media(Exception e){return error(415,"Unsupported content type");}
 @ExceptionHandler(Exception.class) ResponseEntity<?> unexpected(Exception e){org.slf4j.LoggerFactory.getLogger(ApiErrors.class).error("Unhandled request failure",e);return error(500,"Unexpected server error. Check the service logs.");}
}
