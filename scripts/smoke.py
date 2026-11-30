#!/usr/bin/env python3
"""Exercise running services. Uses only local synthetic fixtures; retains append-only evidence."""
import argparse
import csv
import io
import json
import os
import time
from pathlib import Path
import urllib.request
import urllib.error
import uuid

ROOT=Path(__file__).resolve().parent.parent
BASE=os.getenv('API_URL','http://localhost:8080/api/v1')
config=dict(line.split('=',1) for line in (ROOT/'.env').read_text().splitlines() if '=' in line)
results=[]
def request(method,path,body=None,token=None,expected=200,headers=None):
 h=dict(headers or {})
 if isinstance(body,(dict,list)):body=json.dumps(body).encode();h['Content-Type']='application/json'
 if token:h['Authorization']='Bearer '+token
 req=urllib.request.Request(BASE+path,data=body,headers=h,method=method)
 try:
  with urllib.request.urlopen(req,timeout=150) as response:status=response.status;payload=response.read()
 except urllib.error.HTTPError as exc:status=exc.code;payload=exc.read()
 assert status==expected,(path,status,payload.decode()[:500])
 return json.loads(payload) if payload else {}
def check(name,operation):
 value=operation();results.append(name);print('PASS',name,flush=True);return value
def login(username):return request('POST','/auth/login',{'username':username,'password':config['DEV_SEED_PASSWORD']})['token']
def poll(path,token,timeout=180):
 end=time.monotonic()+timeout
 while time.monotonic()<end:
  value=request('GET',path,token=token)
  if value['status']=='COMPLETED':return value
  if value['status']=='FAILED':raise AssertionError(value)
  time.sleep(1)
 raise AssertionError('Job did not complete: '+path)
def run(full=False):
 for attempt in range(60):
  try:
   with urllib.request.urlopen(BASE.removesuffix('/api/v1')+'/actuator/health',timeout=2) as response:
    if response.status==200:break
  except (urllib.error.URLError,TimeoutError,ConnectionError):pass
  time.sleep(1)
 else:raise AssertionError('Backend did not become ready within 60 seconds')
 analyst=login('analyst');admin=login('admin');engineer=login('engineer')
 if full:request('PUT','/datasets/active',{'datasetId':'demo'},engineer)
 check('unauthenticated requests rejected',lambda:request('GET','/sessions',expected=401))
 check('analyst cannot view audit',lambda:request('GET','/audit',token=analyst,expected=403))
 check('analyst cannot start training',lambda:request('POST','/models/train',{'epochs':1},analyst,403))
 summary=check('API-driven statistics',lambda:request('GET','/sessions/statistics',token=analyst))
 assert summary['scanned']>=1 and summary['fprDefinition'].startswith('FP /')
 page=check('ranked sessions ordered',lambda:request('GET','/sessions/ranked?threshold=0.6&size=100',token=analyst))
 assert all(a['score']>=b['score'] for a,b in zip(page['items'],page['items'][1:]))
 s=next((s for s in page['items'] if s['status']=='PENDING'),page['items'][0]);sid=s['id']
 detail=check('timeline and generated explanations',lambda:request('GET','/sessions/'+sid,token=analyst));assert detail['events'] and detail['explanation']
 decision={'sessionId':sid,'decision':'CONFIRMED','comment':'Synthetic integration smoke review','model':'hybrid'}
 if s['status']!='PENDING':decision.update(reconsider=True,reason='Explicit repeat synthetic smoke test')
 check('decision persisted',lambda:request('POST','/feedback',decision,analyst))
 check('duplicate decision returns 409',lambda:request('POST','/feedback',{'sessionId':sid,'decision':'DISMISSED'},analyst,409))
 history=request('GET','/feedback',token=analyst);assert any(f['sessionId']==sid for f in history['items'])
 check('feedback history retained',lambda:history)
 audit=request('GET','/audit?action=SESSION_CONFIRMED',token=admin);assert any(a['entity']==sid for a in audit['items'])
 check('audit persisted',lambda:audit)
 check('ML engineer switches model',lambda:request('PUT','/models/active',{'model':'lstm'},engineer));assert request('GET','/models/active',token=analyst)['model']=='lstm'
 request('PUT','/models/active',{'model':'hybrid'},engineer)
 versions=check('three genuine trained architectures',lambda:request('GET','/models/comparison',token=analyst));assert all(m['status']=='TRAINED' and m['metrics']['trainingLoss'] for m in versions['models'])
 if full:
  # A CERT-shaped CSV fixture, explicitly synthetic. Includes 30 dates and four users.
  boundary='----AnomalyWatch'+uuid.uuid4().hex;parts=[]
  from datetime import datetime,timedelta,timezone
  for source in ['logon','file','http']:
   f=io.StringIO();writer=csv.writer(f);writer.writerow(['user','date','activity','resource','pc','count','bytes','external','department','label'])
   for day in range(30):
    for u in range(4):
     odd=day>10 and (day*4+u)%13==0
     timestamp=(datetime(2026,1,1,tzinfo=timezone.utc)+timedelta(days=day,hours=21 if odd else 9,minutes={'logon':0,'file':5,'http':10}[source])).isoformat()
     writer.writerow([f'FIXTURE{u}',timestamp,{'logon':'Logon','file':'File copy','http':'HTTP'}[source],('https://external.example/upload' if source=='http' and odd else '/shared/report'),f'PC-{u}',312 if odd and source=='file' else 2,48000000 if odd else 12000,str(odd).lower(),'Test',int(odd)])
   parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="files"; filename="{source}.csv"\r\nContent-Type: text/csv\r\n\r\n'.encode()+f.getvalue().encode()+b'\r\n')
  body=b''.join(parts)+f'--{boundary}\r\nContent-Disposition: form-data; name="name"\r\n\r\nSynthetic integration fixture\r\n--{boundary}--\r\n'.encode()
  dataset=check('multipart CSV upload',lambda:request('POST','/datasets/upload',body,engineer,headers={'Content-Type':f'multipart/form-data; boundary={boundary}'}));did=dataset['id']
  check('background preprocessing accepted',lambda:request('POST',f'/datasets/{did}/process',{},engineer))
  completed=check('CSV validation and sessionization completed',lambda:poll(f'/datasets/{did}/processing-status',engineer));assert completed['result']['sessionCount']>=120
  job=check('actual three-model training queued',lambda:request('POST','/models/train',{'epochs':2,'hidden':16},engineer,202))
  check('training, model import and inference completed',lambda:poll('/models/train/'+job['id'],engineer))
  metrics=request('GET','/models/comparison',token=engineer);assert len(metrics['models'])==3 and all(m['metrics']['trainingLoss'] for m in metrics['models'])
  scored=request('GET','/sessions/statistics',token=analyst);assert scored['scored']==scored['scanned'] and scored['scored']>=120
  check('Java-to-Python inference persisted for uploaded fixture',lambda:scored)
  request('PUT','/datasets/active',{'datasetId':'demo'},engineer)
  transfer=check('transfer study queued',lambda:request('POST','/experiments',{'architecture':'hybrid','epochs':2},engineer,202))
  study=check('day 5/10/20 scratch and transfer runs completed',lambda:poll('/models/train/'+transfer['id'],engineer));assert len(study['result']['results'])==6
  check('experiment history persisted',lambda:request('GET','/experiments',token=engineer))
 temporary=login('analyst');request('POST','/auth/logout',token=temporary);check('logout revokes JWT',lambda:request('GET','/auth/me',token=temporary,expected=401))
 output={'passed':len(results),'checks':results,'dataset':'Synthetic fixture only; no genuine CERT experiment claimed.'}
 print(json.dumps(output,indent=2))
 return output
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--full',action='store_true');args=parser.parse_args();run(args.full)
