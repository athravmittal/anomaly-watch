package com.anomalywatch.controller;
import com.anomalywatch.service.SessionService;
import org.springframework.web.bind.annotation.*;
@RestController @RequestMapping("/api/v1")
public class SessionController {
 private final SessionService service;public SessionController(SessionService s){service=s;}
 @GetMapping({"/sessions","/sessions/ranked"}) public Object list(@RequestParam(required=false)String model,@RequestParam(required=false)Double threshold,@RequestParam(required=false)String status,@RequestParam(required=false)String search,@RequestParam(defaultValue="0")int page,@RequestParam(defaultValue="20")int size,@RequestParam(defaultValue="score")String sort,@RequestParam(defaultValue="desc")String direction,@RequestParam(required=false)String from,@RequestParam(required=false)String to,@RequestParam(required=false)String user){return service.page(model,threshold,status,search,page,size,sort,direction,from,to,user);}
 @GetMapping("/sessions/{id}") public Object detail(@PathVariable String id,@RequestParam(required=false)String model){return service.detail(id,model,true);}
 @GetMapping({"/sessions/statistics","/dashboard/overview"}) public Object stats(@RequestParam(required=false)String model,@RequestParam(defaultValue="0.6")double threshold){return service.statistics(model,threshold);}
}
