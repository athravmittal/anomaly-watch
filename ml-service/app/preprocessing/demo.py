"""Deterministic synthetic events, deliberately distinct from CERT results."""
from datetime import datetime,timedelta,timezone
import numpy as np
from app.core import save, dataset_path

USERS=[('ACM2278','Finance'),('CDE1846','Engineering'),('HBB0912','Sales'),('JRM7730','HR'),('LKP5521','IT Ops'),('MTN3308','Legal'),('USR0007','Finance'),('USR0008','Engineering'),('USR0009','Sales'),('USR0010','HR'),('USR0011','IT Ops'),('USR0012','Legal')]

def generate():
    rng=np.random.default_rng(42); sessions=[]
    start=datetime(2026,9,1,tzinfo=timezone.utc)
    for day in range(60):
        for u,(user,dept) in enumerate(USERS):
            unusual=day>=30 and (day*12+u)%17==0
            time=start+timedelta(days=day,hours=(21 if unusual else 8),minutes=int(rng.integers(0,45)))
            events=[]
            types=['Logon','HTTP','File copy','HTTP','Email','Logoff']
            if unusual:types=['Logon','Device connect','File copy','HTTP','Email','Logoff']
            for i,kind in enumerate(types):
                resource={'Logon':f'PC-{u+4400}','Logoff':f'PC-{u+4400}','HTTP':'https://external.example/upload' if unusual else 'https://intranet.local/home','File copy':'/finance/payroll' if unusual else f'/shared/{dept.lower()}/report','Email':'external@example.net' if unusual else 'team@company.local','Device connect':'USB storage'}[kind]
                events.append({'timestamp':(time+timedelta(minutes=8*i)).isoformat(),'type':kind,'resource':resource,'description':kind,'userId':user,'department':dept,'host':f'PC-{u+4400}','count':int(rng.integers(200,350) if unusual and kind=='File copy' else rng.integers(1,8)),'bytes':48000000 if unusual and kind=='Email' else int(rng.integers(10000,500000)), 'external':unusual and kind in ('HTTP','Email')})
            identifier=f'S-{10000+day*12+u}'
            if day==56 and u<6:
                identifier=['S-20417','S-20388','S-20352','S-20301','S-20274','S-20219'][u]
                # Reference IDs use real event features, never assigned scores.
                for i,e in enumerate(events):
                    e['timestamp']=(start+timedelta(days=day,hours=21,minutes=8*i)).isoformat()
                events[1].update(type='Device connect',resource='USB storage',description='USB storage connected',count=1)
                events[2].update(count=312,resource='/finance/payroll')
                events[3].update(resource='https://external.example/upload',external=True)
                unusual=True
            sessions.append({'id':identifier,'userId':user,'department':dept,'startedAt':events[0]['timestamp'],'endedAt':events[-1]['timestamp'],'events':events,'label':int(unusual)})
    payload={'id':'demo','mode':'DEMO','sessions':sessions,'report':{'accepted':sum(len(s['events']) for s in sessions),'invalid':0,'duplicates':0,'errors':[],'source':'Deterministic synthetic events. Not CERT data.'}}
    save(dataset_path('demo'),payload)
    return payload
