// Models an HTTP 500 response on the training submission boundary.
const http = require('http');
http.createServer((req,res)=>{
  res.setHeader('Content-Type','application/json');
  if(req.method==='POST' && req.url==='/ml/train'){
    res.statusCode=500;res.end(JSON.stringify({message:'Injected ML training dependency failure'}));
  }else {res.statusCode=501;res.end(JSON.stringify({message:'Endpoint not modelled in this failure fixture'}));}
}).listen(process.env.PORT);
