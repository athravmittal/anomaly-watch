#!/usr/bin/env python3
"""Pass short-lived JWTs to the CLI on stdin, with no credential files or argv values."""
import json
import subprocess
import sys
from pathlib import Path
import urllib.request
root=Path(__file__).resolve().parent.parent
config=dict(line.split('=',1) for line in (root/'.env').read_text().splitlines() if '=' in line)
base='http://localhost:8080/api/v1'
def login(username):
 req=urllib.request.Request(base+'/auth/login',data=json.dumps({'username':username,'password':config['DEV_SEED_PASSWORD']}).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(req) as r:return json.load(r)['token']
a=login('analyst');admin=login('admin')
req=urllib.request.Request(base+'/sessions?threshold=0.6&status=PENDING&size=1',headers={'Authorization':'Bearer '+a})
with urllib.request.urlopen(req) as r:items=json.load(r)['items']
if not items:raise SystemExit('No pending scored session available for the synthetic smoke review')
values=[{'analyst_token':a,'admin_token':admin,'test_session':items[0]['id']}]
result=subprocess.run(['postman','collection','run','postman/collections/Anomaly Watch Smoke','-d','/dev/stdin','--no-report-events'],input=json.dumps(values),text=True,cwd=root)
sys.exit(result.returncode)
