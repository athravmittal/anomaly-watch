import copy
import numpy as np
import pytest
import torch
from app.preprocessing.demo import generate
from app.preprocessing.pipeline import normalize,sessionize
from app.models.autoencoders import MODELS
from app.training.features import FeaturePipeline,FEATURES,chronological_split
from app.training.engine import normalized,evaluate

def event(user,time,kind='Logon'):
 return {'userId':user,'department':'IT','timestamp':time,'type':kind,'resource':'pc','description':kind,'count':1,'bytes':0,'external':False,'label':None}
def test_normalization_rejects_invalid_and_preserves_unknown_labels():
 e=normalize({'user':'A','date':'10/01/2026 09:00:00','pc':'PC-1','activity':'Logon'},'logon',{},'Asia/Kolkata')
 assert e['timestamp'].startswith('2026-10-01T03:30:00') and e['label'] is None
 with pytest.raises(ValueError):normalize({'date':'bad'},'file',{},'UTC')
def test_sessionization_never_mixes_users_and_honours_logoff_and_gap():
 events=[event('A','2026-01-01T09:00:00+00:00'),event('A','2026-01-01T09:10:00+00:00','Logoff'),event('A','2026-01-01T09:12:00+00:00'),event('A','2026-01-01T12:00:00+00:00'),event('B','2026-01-01T09:00:00+00:00')]
 result=sessionize(events,60)
 assert len(result)==4
 assert all(len({e['userId'] for e in s['events']})==1 for s in result)
def test_split_features_labels_and_long_session_windows():
 data=generate()['sessions'];train,val,test=chronological_split(data)
 assert max(s['endedAt'][:10] for s in train)<min(s['startedAt'][:10] for s in val)
 assert max(s['endedAt'][:10] for s in val)<min(s['startedAt'][:10] for s in test)
 normal=[s for s in train if s['label']==0];pipe=FeaturePipeline().fit(normal)
 original=pipe.state();altered=copy.deepcopy(normal[0]);altered['label']=1
 assert np.array_equal(pipe.raw(normal[0]),pipe.raw(altered))
 pipe.encode(test,24);assert pipe.state()==original
 long=copy.deepcopy(test[0]);long['events']*=10
 x,m,owner,offset=pipe.encode([long],24)
 assert m.sum()==60 and len(x)==3 and offset==[0,24,48]
 assert 'label' not in FEATURES
@pytest.mark.parametrize('architecture',MODELS)
def test_models_masked_forward_and_real_gradients(architecture):
 torch.manual_seed(42);model=MODELS[architecture](len(FEATURES),hidden=16,sequenceLength=8)
 x=torch.randn(3,8,len(FEATURES));mask=torch.tensor([[1]*6+[0]*2,[1]*8,[1]*4+[0]*4],dtype=torch.bool)
 reconstruction,attention=model(x,mask)
 assert reconstruction.shape==x.shape and torch.isfinite(reconstruction).all()
 loss=(((reconstruction-x)**2)*mask.unsqueeze(-1)).mean();loss.backward()
 assert any(p.grad is not None and p.grad.abs().sum()>0 for p in model.parameters())
 if attention is not None:
  assert torch.allclose(attention.sum(1),torch.ones(3)) and torch.all(attention[~mask]==0)
def test_recurrent_and_transformer_ignore_padding_values():
 for arch in ('lstm','transformer','hybrid'):
  model=MODELS[arch](len(FEATURES),hidden=16,sequenceLength=8);model.eval();x=torch.randn(1,8,len(FEATURES));mask=torch.tensor([[True]*4+[False]*4]);changed=x.clone();changed[:,4:]=100
  with torch.no_grad():a,_=model(x,mask);b,_=model(changed,mask)
  assert torch.allclose(a[:,:4],b[:,:4],atol=1e-5)
def test_scoring_monotonic_and_fpr_definition():
 assert normalized(0,1)==0 and normalized(100,1)<=1
 assert normalized(.1,1)<normalized(1,1)
 m=evaluate([0,0,0,1],[.1,.9,.2,.99],.6)
 assert m['fpr']==pytest.approx(1/3) and m['confusionMatrix']=={'tn':2,'fp':1,'fn':0,'tp':1}
 assert evaluate([None,None],[.2,.8],.6)['f1'] is None

def test_sessions_crossing_partition_cutoffs_are_excluded():
 data=generate()['sessions'];train,val,test=chronological_split(data)
 crossing=copy.deepcopy(train[-1]);crossing['id']='CROSSING';crossing['endedAt']=val[0]['startedAt']
 groups=chronological_split(data+[crossing])
 assert not any(s['id']=='CROSSING' for group in groups for s in group)
