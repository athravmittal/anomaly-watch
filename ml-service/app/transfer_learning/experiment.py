"""Disjoint users and calendar windows; source training never sees target test days."""
import copy
import uuid
from datetime import datetime,timedelta
import numpy as np
import torch
from app.core import serialized,ARTIFACTS,read,save,dataset_path,now
from app.models.autoencoders import MODELS
from app.training.features import FeaturePipeline,FEATURES
from app.training.engine import fit_model,errors,normalized,evaluate,select_threshold

@serialized
def experiment(request,progress):
    dataset=read(dataset_path(request.datasetId));sessions=dataset['sessions'];users=sorted(set(s['userId'] for s in sessions))
    if len(users)<4:raise ValueError('Transfer study needs at least four users')
    source_users=users[:len(users)//2];target_users=users[len(users)//2:]
    start=min(datetime.fromisoformat(s['startedAt']) for s in sessions);onboarding=start+timedelta(days=20);cutoff=onboarding+timedelta(days=20)
    source=[s for s in sessions if s['userId'] in source_users and datetime.fromisoformat(s['endedAt'])<onboarding and s.get('label')!=1]
    test=[s for s in sessions if s['userId'] in target_users and datetime.fromisoformat(s['startedAt'])>=cutoff]
    if len(source)<10 or len(test)<10:raise ValueError('Need source history before target onboarding (day 20) and held-out target sessions after 20 history days (calendar day 40)')
    pipeline=FeaturePipeline().fit(source)
    config={'epochs':request.epochs,'hidden':24,'layers':1,'dropout':.1,'batchSize':32,'learningRate':.003,'sequenceLength':24,'seed':request.seed,'optimizer':'adam'}
    torch.manual_seed(request.seed);pretrained=MODELS[request.architecture](len(FEATURES),**config);fit_model(pretrained,pipeline,source,config)
    initial=copy.deepcopy(pretrained.state_dict());rows=[]
    for j,day in enumerate((5,10,20)):
        end=onboarding+timedelta(days=day)
        history=sorted([s for s in sessions if s['userId'] in target_users and datetime.fromisoformat(s['startedAt'])>=onboarding and datetime.fromisoformat(s['endedAt'])<end],key=lambda s:s['startedAt'])
        dates=sorted(set(s['startedAt'][:10] for s in history));split=dates[max(1,int(len(dates)*.8))] if len(dates)>1 else ''
        training=[s for s in history if s['startedAt'][:10]<split and s['endedAt'][:10]<split and s.get('label')!=1];validation=[s for s in history if s['startedAt'][:10]>=split]
        if len(training)<4 or not validation:raise ValueError(f'Insufficient day-{day} target history')
        for mode in ('scratch','transfer'):
            torch.manual_seed(request.seed);model=MODELS[request.architecture](len(FEATURES),**config)
            # Same source-only representation and target data for both conditions.
            losses=fit_model(model,pipeline,training,config,initial=initial if mode=='transfer' else None,freeze=mode=='transfer')
            val_errors=errors(model,pipeline,validation,config);norm=[e['error'] for e,s in zip(val_errors,validation) if s.get('label')!=1]
            scale=max(float(np.quantile(norm or [e['error'] for e in val_errors],.95))*(2/3),1e-8)
            pairs=[(s['label'],normalized(e['error'],scale)) for e,s in zip(val_errors,validation) if s.get('label') is not None]
            threshold=select_threshold(*map(list,zip(*pairs))) if pairs else .6
            test_errors=errors(model,pipeline,test,config);metrics=evaluate([s.get('label') for s in test],[normalized(e['error'],scale) for e in test_errors],threshold)
            rows.append({'day':day,'condition':mode,'trainSessions':len(training),'validationSessions':len(validation),'testSessions':len(test),'metrics':metrics,'trainingLoss':losses})
            progress((j*2+(1 if mode=='scratch' else 2))/6,f'Day {day}: {mode}')
    result={'id':str(uuid.uuid4()),'createdAt':now(),'datasetId':request.datasetId,'mode':dataset['mode'],'architecture':request.architecture,'seed':request.seed,'sourceUsers':source_users,'targetUsers':target_users,'protocol':'calendar-causal-v2','targetOnboarding':onboarding.isoformat(),'sourceTrainingEnd':onboarding.isoformat(),'testStart':cutoff.isoformat(),'transferred':'All state_dict parameters; encoder frozen during target fine-tuning. Scratch has no frozen parameters.','featureFit':'Source users only, before target onboarding; shared representation for both conditions.','config':config,'results':rows}
    save(ARTIFACTS/f'experiment-{result["id"]}.json',result)
    return result
