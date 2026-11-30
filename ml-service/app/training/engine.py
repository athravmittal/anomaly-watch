import time
import uuid
from pathlib import Path
import numpy as np
import torch
from sklearn.metrics import precision_recall_fscore_support,confusion_matrix,roc_auc_score,average_precision_score,precision_recall_curve
from app.core import serialized,ARTIFACTS,read,save,now,dataset_path
from app.models.autoencoders import MODELS
from app.training.features import FeaturePipeline,FEATURES,chronological_split

torch.set_num_threads(2)
NAMES={'lstm':'LSTM / GRU Autoencoder','transformer':'Transformer Autoencoder','hybrid':'Hybrid LSTM + Attention'}

def mse(reconstruction,x,mask):
    return (((reconstruction-x)**2)*mask.unsqueeze(-1)).sum()/(mask.sum()*x.size(-1))

def fit_model(model,pipeline,sessions,config,progress=lambda *_:None,initial=None,freeze=False):
    torch.manual_seed(config['seed'])
    if initial:model.load_state_dict(initial)
    if freeze:
        for param in model.encoder.parameters():param.requires_grad=False
    x,mask,_,_=pipeline.encode(sessions,config['sequenceLength']);x=torch.from_numpy(x);mask=torch.from_numpy(mask)
    optimizer=(torch.optim.AdamW if config.get('optimizer')=='adamw' else torch.optim.Adam)([p for p in model.parameters() if p.requires_grad],lr=config['learningRate'])
    generator=torch.Generator().manual_seed(config['seed']);losses=[]
    for epoch in range(config['epochs']):
        model.train();total=0.;count=0
        for ids in torch.randperm(len(x),generator=generator).split(config['batchSize']):
            optimizer.zero_grad();reconstruction,_=model(x[ids],mask[ids]);loss=mse(reconstruction,x[ids],mask[ids]);loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),1);optimizer.step();total+=loss.item()*len(ids);count+=len(ids)
        losses.append(total/count);progress((epoch+1)/config['epochs'],f'Epoch {epoch+1}/{config["epochs"]}')
    return losses

def errors(model,pipeline,sessions,config):
    x,mask,owners,offsets=pipeline.encode(sessions,config['sequenceLength'])
    result=[{'sum':0.,'count':0,'feature':np.zeros(len(FEATURES)),'events':[],'attention':[]} for _ in sessions]
    model.eval()
    with torch.no_grad():
        for base in range(0,len(x),128):
            tx=torch.from_numpy(x[base:base+128]);tm=torch.from_numpy(mask[base:base+128]);rec,attention=model(tx,tm);err=((rec-tx)**2).numpy()
            for j in range(len(tx)):
                index=base+j;owner=owners[index];valid=err[j][mask[index]];entry=result[owner]
                entry['sum']+=float(valid.sum());entry['count']+=valid.size;entry['feature']+=valid.sum(0)
                entry['events'].extend(valid.mean(1).tolist())
                entry['attention'].extend(attention[j][tm[j]].tolist() if attention is not None else [])
    for r in result:r['error']=r['sum']/r['count'];r['feature']=(r['feature']/(r['count']/len(FEATURES))).tolist()
    return result

def normalized(error,scale):
    # 95th percentile normal validation error maps to 0.60.
    return float(max(0,error)/(max(0,error)+max(scale,1e-8)))

def select_threshold(labels,scores):
    if len(set(labels))<2:return .6
    candidates=np.unique(np.r_[.6,scores]);best=max(candidates,key=lambda t:(precision_recall_fscore_support(labels,np.array(scores)>=t,average='binary',zero_division=0)[2],t))
    return float(best)

def evaluate(labels,scores,threshold):
    valid=[(y,s) for y,s in zip(labels,scores) if y is not None]
    if not valid:return {'status':'UNLABELLED','threshold':threshold,'sampleCount':0,'f1':None,'fpr':None}
    y,s=map(np.asarray,zip(*valid));pred=s>=threshold
    precision,recall,f1,_=precision_recall_fscore_support(y,pred,average='binary',zero_division=0)
    tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel();p,r,t=precision_recall_curve(y,s)
    return {'status':'EVALUATED','sampleCount':len(y),'threshold':threshold,'precision':float(precision),'recall':float(recall),'f1':float(f1),'fpr':float(fp/(fp+tn)) if fp+tn else None,'rocAuc':float(roc_auc_score(y,s)) if len(set(y))==2 else None,'prAuc':float(average_precision_score(y,s)) if len(set(y))==2 else None,'confusionMatrix':{'tn':int(tn),'fp':int(fp),'fn':int(fn),'tp':int(tp)},'prCurve':[{'precision':float(a),'recall':float(b)} for a,b in zip(p[::max(1,len(p)//100)],r[::max(1,len(r)//100)])]}

def list_models(dataset_id=None):
    result=[read(p) for p in (ARTIFACTS/'models').glob('*/metadata.json')]
    return sorted([m for m in result if dataset_id is None or m['datasetId']==dataset_id],key=lambda m:m['trainedAt'],reverse=True)

def load_model(architecture,dataset_id,version_id=None):
    versions=[m for m in list_models(dataset_id) if m['architecture']==architecture and (not version_id or m['id']==version_id)]
    if not versions:raise ValueError(f'{architecture} is NOT TRAINED for this dataset')
    metadata=versions[0];folder=ARTIFACTS/'models'/metadata['id'];pipeline=FeaturePipeline.load(read(folder/'pipeline.json'))
    model=MODELS[architecture](len(FEATURES),**metadata['config']);model.load_state_dict(torch.load(folder/'weights.pt',map_location='cpu',weights_only=True));model.eval()
    return model,pipeline,metadata

@serialized
def train(request,progress):
    dataset=read(dataset_path(request.datasetId));train_sessions,val,test=chronological_split(dataset['sessions'])
    normal=[s for s in train_sessions if s.get('label')!=1]
    if len(normal)<10:raise ValueError('At least 10 training sessions without positive labels are required')
    pipeline=FeaturePipeline().fit(normal);config=request.model_dump(exclude={'datasetId','architectures'});results=[]
    for i,arch in enumerate(request.architectures):
        torch.manual_seed(request.seed);model=MODELS[arch](len(FEATURES),**config);start=time.perf_counter()
        losses=fit_model(model,pipeline,normal,config,lambda p,d:progress((i+p)/len(request.architectures),NAMES[arch]+': '+d))
        seconds=time.perf_counter()-start
        val_errors=errors(model,pipeline,val,config);normal_errors=[e['error'] for s,e in zip(val,val_errors) if s.get('label')!=1]
        scale=max(float(np.quantile(normal_errors or [e['error'] for e in val_errors],.95))*(2/3),1e-8)
        val_scores=[normalized(e['error'],scale) for e in val_errors];labelled=[(s['label'],v) for s,v in zip(val,val_scores) if s.get('label') is not None]
        threshold=select_threshold(*map(list,zip(*labelled))) if labelled else .6
        start=time.perf_counter();test_errors=errors(model,pipeline,test,config);latency=(time.perf_counter()-start)*1000/len(test)
        metrics=evaluate([s.get('label') for s in test],[normalized(e['error'],scale) for e in test_errors],threshold)
        metrics.update(trainingSeconds=seconds,inferenceMs=latency,trainingLoss=losses)
        version=str(uuid.uuid4());folder=ARTIFACTS/'models'/version;folder.mkdir()
        torch.save(model.state_dict(),folder/'weights.pt');save(folder/'pipeline.json',pipeline.state())
        metadata={'id':version,'architecture':arch,'name':NAMES[arch],'status':'TRAINED','datasetId':dataset['id'],'mode':dataset['mode'],'trainedAt':now(),'config':config,'scoreScale':scale,'scoreMapping':'ratio-v1','metrics':metrics,'artifact':f'models/{version}/weights.pt','split':{'excludedBoundary':len(dataset['sessions'])-len(train_sessions)-len(val)-len(test),'train':len(train_sessions),'normalTrain':len(normal),'validation':len(val),'test':len(test),'trainEnd':train_sessions[-1]['startedAt'],'validationEnd':val[-1]['startedAt'],'testStart':test[0]['startedAt']}}
        save(folder/'metadata.json',metadata);results.append(metadata)
    return {'models':results}

@serialized
def score(request,progress=lambda *_:None):
    dataset=read(dataset_path(request.datasetId));sessions=dataset['sessions'];model,pipeline,metadata=load_model(request.architecture,request.datasetId,request.versionId)
    evidence=errors(model,pipeline,sessions,metadata['config']);result=[]
    for s,e in zip(sessions,evidence):
        contributions=sorted(zip(FEATURES,e['feature']),key=lambda v:v[1],reverse=True)
        event_order=sorted(range(len(e['events'])),key=lambda i:e['events'][i],reverse=True)
        explanation=[]
        user=s['userId'];baseline_hour=pipeline.hours.get(user)
        if baseline_hour is not None:
            unusual=[event for event in s['events'] if min(abs(float(event['timestamp'][11:13])-baseline_hour),24-abs(float(event['timestamp'][11:13])-baseline_hour))>=3]
            if unusual:explanation.append(f"Activity at {unusual[0]['timestamp'][11:16]} UTC differs from this user's training-hour average of {int(baseline_hour):02d}:{int((baseline_hour%1)*60):02d} UTC.")
        baseline_count=max(0,float(np.expm1(pipeline.mean[FEATURES.index('file_count_log')])))
        copies=[event for event in s['events'] if event['type']=='File copy' and event.get('count',0)>max(10,baseline_count*3)]
        if copies:explanation.append(f"A file-copy event contains {copies[0]['count']:.0f} items, compared with a training geometric baseline of {baseline_count:.1f} items per event.")
        novel=[event for event in s['events'] if event['resource'] not in pipeline.resources.get(user,[])]
        if novel:explanation.append(f"Resource {novel[0]['resource']} was absent from this user's training history.")
        copied=False
        for event in s['events']:
            if event['type']=='File copy':copied=True
            elif copied and event.get('external') and event['type'] in ('HTTP','Email'):
                explanation.append(f"External {event['type']} activity follows a file-copy event at {event['timestamp'][11:16]} UTC.");break
        if not explanation:
            event=s['events'][event_order[0]]
            explanation.append(f"{event['type']} on {event['resource']} at {event['timestamp'][11:16]} UTC has the largest event reconstruction error ({e['events'][event_order[0]]:.3f}).")
        feature_labels={'hour_sin':'activity timing','hour_cos':'activity timing','weekday_sin':'day of week','weekday_cos':'day of week','weekend':'weekend activity','file_count_log':'event volume','bytes_log':'data volume','external':'external access','session_duration_log':'session duration','user_resource_novelty':'resource novelty','user_hour_deviation':'deviation from usual hours','event_frequency_log':'event frequency'}
        names=list(dict.fromkeys(feature_labels.get(k,k.replace('type_','event type: ')) for k,v in contributions[:3]))
        explanation.append('Model evidence is strongest for '+', '.join(names)+'.')
        weights=e['attention'];total=sum(weights) or 1
        result.append({'sessionId':s['id'],'score':(normalized(e['error'],metadata['scoreScale']) if metadata.get('scoreMapping')=='ratio-v1' else float(1-np.exp(-max(0,e['error'])/max(metadata['scoreScale'],1e-8)))),'reconstructionError':e['error'],'versionId':metadata['id'],'architecture':request.architecture,'explanation':' '.join(explanation),'topSignal':' + '.join(s['events'][idx]['type'] for idx in event_order[:2]),'featureContributions':[{'feature':k,'error':float(v)} for k,v in contributions],'events':[{'importance':float(v/(max(e['events']) or 1)),'attention':float(weights[i]/total) if weights else None} for i,v in enumerate(e['events'])]})
    save(ARTIFACTS/f'scores-{request.datasetId}-{request.architecture}.json',result)
    progress(1,'Inference completed')
    return {'datasetId':request.datasetId,'architecture':request.architecture,'versionId':metadata['id'],'scores':result}

def datetime_hour(value):
    return value[11:16]+' UTC'
