from collections import defaultdict
from datetime import datetime
import math
import numpy as np

TYPES=['Logon','Logoff','Failed logon','Device connect','Device disconnect','File copy','HTTP','Email','Other']
FEATURES=['hour_sin','hour_cos','weekday_sin','weekday_cos','weekend','file_count_log','bytes_log','external','session_duration_log','user_resource_novelty','user_hour_deviation','event_frequency_log']+[f'type_{t}' for t in TYPES]

class FeaturePipeline:
    def __init__(self):
        self.resources={};self.hours={};self.mean=None;self.scale=None
    def fit(self,sessions):
        resources=defaultdict(set);hours=defaultdict(list)
        for s in sessions:
            for e in s['events']:
                resources[s['userId']].add(e['resource']);hours[s['userId']].append(datetime.fromisoformat(e['timestamp']).hour)
        self.resources={k:sorted(v) for k,v in resources.items()}
        self.hours={k:float(np.mean(v)) for k,v in hours.items()}
        arrays=np.concatenate([self.raw(s) for s in sessions])
        self.mean=arrays.mean(0);self.scale=np.maximum(arrays.std(0),0.25)
        return self
    def raw(self,session):
        rows=[];events=session['events'];user=session['userId']
        duration=max(0,(datetime.fromisoformat(session['endedAt'])-datetime.fromisoformat(session['startedAt'])).total_seconds()/60)
        for e in events:
            time=datetime.fromisoformat(e['timestamp']);hour=time.hour+time.minute/60
            delta=abs(hour-self.hours.get(user,9));delta=min(delta,24-delta)
            row=[math.sin(hour*math.pi/12),math.cos(hour*math.pi/12),math.sin(time.weekday()*2*math.pi/7),math.cos(time.weekday()*2*math.pi/7),float(time.weekday()>=5),math.log1p(e.get('count',0)),math.log1p(e.get('bytes',0)),float(e.get('external',False)),math.log1p(duration),float(e['resource'] not in self.resources.get(user,[])),delta/12,math.log1p(sum(x['type']==e['type'] for x in events))]
            row += [float(e['type']==t or (t=='Other' and e['type'] not in TYPES)) for t in TYPES]
            rows.append(row)
        return np.asarray(rows,dtype=np.float32)
    def encode(self,sessions,length):
        # All events contribute: long sessions become non-overlapping windows.
        sequences=[];masks=[];owners=[];offsets=[]
        for owner,s in enumerate(sessions):
            raw=(self.raw(s)-self.mean)/self.scale
            for offset in range(0,len(raw),length):
                chunk=raw[offset:offset+length];x=np.zeros((length,len(FEATURES)),np.float32);mask=np.zeros(length,bool)
                x[:len(chunk)]=chunk;mask[:len(chunk)]=True
                sequences.append(x);masks.append(mask);owners.append(owner);offsets.append(offset)
        return np.stack(sequences),np.stack(masks),owners,offsets
    def state(self):
        return {'resources':self.resources,'hours':self.hours,'mean':self.mean.tolist(),'scale':self.scale.tolist(),'features':FEATURES}
    @classmethod
    def load(cls,state):
        obj=cls();obj.resources=state['resources'];obj.hours=state['hours'];obj.mean=np.array(state['mean'],np.float32);obj.scale=np.array(state['scale'],np.float32);return obj

def chronological_split(sessions):
    # Date groups keep adjacent sessions from a single day in the same partition.
    dates=sorted(set(s['startedAt'][:10] for s in sessions))
    if len(dates)<5:raise ValueError('Training needs at least 5 distinct dates for chronological train/validation/test splits')
    a=max(1,int(len(dates)*.6));b=max(a+1,int(len(dates)*.8))
    groups=[[],[],[]]
    for s in sorted(sessions,key=lambda s:s['startedAt']):
        partition=0 if s['startedAt'][:10]<dates[a] else 1 if s['startedAt'][:10]<dates[b] else 2
        if partition<2 and s['endedAt'][:10]>=dates[a if partition==0 else b]:
            continue  # A session spanning a split boundary cannot enter both periods.
        groups[partition].append(s)
    if not all(groups):raise ValueError('No sessions remain in one of the leakage-free date partitions')
    return groups
