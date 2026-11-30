"""Configurable CERT adapters. SQLite orders deduplicated chunks on disk."""
import hashlib
import json
import sqlite3
import tempfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import pandas as pd
from app.core import DATA, dataset_path, save

ALIASES = {
    'timestamp': ['timestamp','date','time','datetime'],
    'userId': ['user','user_id','userid','employee_id'],
    'resource': ['resource','filename','url','to','pc'],
    'activity': ['activity','action','event_type','type'],
    'department': ['department','dept'],
    'host': ['pc','host','computer'],
    'count': ['count','file_count','attachments'],
    'bytes': ['bytes','size','attachment_size'],
}
TYPES = {'logon':'Logon', 'device':'Device connect', 'file':'File copy', 'http':'HTTP', 'email':'Email'}

def timestamp(value, timezone):
    parsed = pd.to_datetime(value, errors='coerce')
    if pd.isna(parsed):
        raise ValueError('Invalid timestamp')
    if parsed.tzinfo is None:
        parsed = parsed.tz_localize(ZoneInfo(timezone), ambiguous='raise', nonexistent='raise')
    return parsed.tz_convert('UTC').isoformat()

def normalize(row, source, field_map, timezone):
    row = {str(k).strip().lower(): str(v).strip() for k,v in row.items()}
    def get(key, default=''):
        candidates = [field_map[key].lower()] if key in field_map else ALIASES.get(key,[key])
        return next((row[k] for k in candidates if row.get(k) and row[k].lower() not in ('nan','none')), default)
    user = get('userId')
    if not user: raise ValueError('Missing user')
    activity = get('activity', source).lower()
    event_type = TYPES.get(source, 'Other')
    if 'logoff' in activity: event_type = 'Logoff'
    elif 'fail' in activity: event_type = 'Failed logon'
    elif source == 'device' and 'disconnect' in activity: event_type = 'Device disconnect'
    def number(key):
        try: return max(0, float(get(key,'0')))
        except ValueError: return 0.0
    resource = get('resource', get('host','Unknown'))[:1000]
    # Explicit numeric labels are metadata only. Unknown labels stay unknown.
    label_raw = row.get('label', row.get('ground_truth',''))
    label = int(label_raw) if label_raw in ('0','1') else None
    return {'timestamp':timestamp(get('timestamp'),timezone), 'type':event_type,
            'resource':resource, 'description':get('activity', event_type)[:500],
            'userId':user[:100], 'department':get('department','Unknown')[:100],
            'host':get('host')[:200], 'count':number('count'), 'bytes':number('bytes'),
            'external':row.get('external','').lower() in ('true','1') or ('http' in resource and not any(x in resource for x in ('.local','intranet'))),
            'label':label}

def make_session(events):
    first,last = events[0],events[-1]
    key=first['userId']+'|'+first['timestamp']
    labels=[e.pop('label',None) for e in events]
    label = 1 if 1 in labels else (0 if labels and all(x==0 for x in labels) else None)
    return {'id':'S-'+hashlib.sha256(key.encode()).hexdigest()[:12].upper(),
            'userId':first['userId'],'department':first['department'],
            'startedAt':first['timestamp'],'endedAt':last['timestamp'], 'label':label, 'events':events}

def sessionize(events, inactivity_minutes=60):
    sessions=[]; current=[]; previous=None
    for event in events:
        current_time=datetime.fromisoformat(event['timestamp'])
        if current and (event['userId']!=current[0]['userId'] or
                        (current_time-previous).total_seconds()>inactivity_minutes*60 or current[-1]['type']=='Logoff'):
            sessions.append(make_session(current)); current=[]
        current.append(event); previous=current_time
    if current: sessions.append(make_session(current))
    return sorted(sessions,key=lambda s:s['startedAt'])

def process(request, progress):
    paths=[]
    for name in request.files:
        path=(DATA/'raw'/name).resolve()
        if not path.is_relative_to(DATA/'raw') or not path.is_file() or path.suffix.lower()!='.csv':
            raise ValueError('Only existing CSVs within the raw storage root are accepted')
        paths.append(path)
    accepted=duplicates=invalid=0; errors=[]; departments={}
    for path in paths:
        if 'ldap' in path.name.lower():
            for chunk in pd.read_csv(path,chunksize=10000,dtype=str,keep_default_na=False):
                for row in chunk.to_dict('records'):
                    row={str(k).lower():v for k,v in row.items()}
                    uid=row.get('user_id',row.get('user',''))
                    if uid: departments[uid]=row.get('department','Unknown')
    with tempfile.TemporaryDirectory() as tmp:
        db=sqlite3.connect(Path(tmp)/'events.sqlite')
        db.execute('CREATE TABLE events (fingerprint TEXT PRIMARY KEY, user TEXT, time TEXT, data TEXT)')
        for index,path in enumerate(paths):
            source=next((s for s in TYPES if s in path.name.lower()),'other')
            if 'ldap' in path.name.lower(): continue
            for chunk in pd.read_csv(path,chunksize=10000,dtype=str,keep_default_na=False):
                for line,row in enumerate(chunk.to_dict('records')):
                    try:
                        event=normalize(row,source,request.fieldMap,request.timezone)
                        event['department']=departments.get(event['userId'],event['department'])
                        value=json.dumps(event,sort_keys=True)
                        fingerprint=hashlib.sha256(value.encode()).hexdigest()
                        before=db.total_changes
                        db.execute('INSERT OR IGNORE INTO events VALUES (?,?,?,?)',(fingerprint,event['userId'],event['timestamp'],value))
                        if db.total_changes==before:duplicates+=1
                        else:accepted+=1
                    except (ValueError,TypeError,KeyError) as exc:
                        invalid+=1
                        if len(errors)<100:errors.append({'file':path.name,'row':accepted+duplicates+invalid+1,'reason':str(exc)})
                db.commit()
            progress((index+1)/len(paths)*0.8,'Normalizing CSV chunks')
        if not accepted: raise ValueError('No valid events. Check field mapping and timestamps.')
        sessions=sessionize((json.loads(row[0]) for row in db.execute('SELECT data FROM events ORDER BY user,time')),request.inactivityMinutes)
        db.close()
    for session in sessions:
        session['id']='S-'+hashlib.sha256((request.datasetId+session['id']).encode()).hexdigest()[:16].upper()
    payload={'id':request.datasetId,'mode':'UPLOADED','sessions':sessions,'report':{'accepted':accepted,'duplicates':duplicates,'invalid':invalid,'errors':errors,'inactivityMinutes':request.inactivityMinutes,'timezone':request.timezone}}
    save(dataset_path(request.datasetId),payload)
    return {'datasetId':request.datasetId,'sessionCount':len(sessions),'report':payload['report']}
