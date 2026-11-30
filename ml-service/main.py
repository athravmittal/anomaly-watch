import os
import secrets
from contextlib import asynccontextmanager
from fastapi import FastAPI,Depends,HTTPException
from fastapi.security import APIKeyHeader
from app.logging_config import configure
configure()
from app.core import ARTIFACTS,dataset_path,read,submit,job
from app.schemas import ProcessRequest,TrainRequest,ScoreRequest,ExplainRequest,TransferRequest,HealthResponse,JobResponse,ScoreResponse,ScoreItem
from app.preprocessing.pipeline import process,sessionize
from app.preprocessing.demo import generate
from app.training.engine import train,score,list_models
from app.transfer_learning.experiment import experiment

@asynccontextmanager
async def lifespan(app):
    if os.getenv('DEMO_MODE','true').lower()=='true' and not dataset_path('demo').exists():generate()
    yield

app=FastAPI(title='Anomaly Watch ML Service',version='1.0.0',lifespan=lifespan)

def authorize(x_service_key: str | None=Depends(APIKeyHeader(name='X-Service-Key',auto_error=False))):
    expected=os.environ.get('ML_SERVICE_KEY','')
    if not expected or not secrets.compare_digest(x_service_key or '',expected):raise HTTPException(401,'Service credentials required')

@app.exception_handler(ValueError)
async def bad_value(request,exc):
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=422,content={'message':str(exc)})
@app.exception_handler(FileNotFoundError)
async def missing(request,exc):
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=404,content={'message':'Dataset, model or job not found'})
@app.get('/health',response_model=HealthResponse)
def health():return {'status':'UP','service':'anomaly-watch-ml'}

from fastapi import APIRouter
router=APIRouter(prefix='/ml',dependencies=[Depends(authorize)])
@router.post('/preprocess',status_code=202,response_model=JobResponse,response_model_exclude_none=True)
def preprocess(request:ProcessRequest):return submit('PREPROCESS',process,request=request)
@router.post('/sessionize',response_model=JobResponse,response_model_exclude_none=True,status_code=202)
def sessionize_api(request:ProcessRequest):
    # Reuses validated normalization and disk-based ordering, preventing caller-provided event bypass.
    return submit('SESSIONIZE',process,request=request)
@router.get('/datasets/{dataset_id}')
def dataset(dataset_id:str):return read(dataset_path(dataset_id))
@router.get('/jobs/{job_id}',response_model=JobResponse,response_model_exclude_none=True)
@router.get('/train/{job_id}',response_model=JobResponse,response_model_exclude_none=True)
def get_job(job_id:str):return job(job_id)
@router.post('/train',status_code=202,response_model=JobResponse,response_model_exclude_none=True)
def training(request:TrainRequest):return submit('TRAIN',train,request=request)
@router.post('/score',response_model=ScoreResponse)
def scoring(request:ScoreRequest):return score(request)
@router.post('/score-job',status_code=202,response_model=JobResponse,response_model_exclude_none=True)
def scoring_job(request:ScoreRequest):return submit('SCORE',score,request=request)
@router.post('/explain',response_model=ScoreItem)
def explain(request:ExplainRequest):
    result=score(request)
    found=next((s for s in result['scores'] if s['sessionId']==request.sessionId),None)
    if found is None:raise HTTPException(404,'Session not found')
    return found
@router.get('/models')
@router.get('/models/compare')
def models(datasetId:str|None=None):return {'models':list_models(datasetId)}
@router.post('/transfer-learning/experiment',status_code=202,response_model=JobResponse,response_model_exclude_none=True)
def transfer(request:TransferRequest):return submit('TRANSFER',experiment,request=request)
@router.get('/transfer-learning/results')
def transfer_results():return {'experiments':[read(p) for p in sorted(ARTIFACTS.glob('experiment-*.json'),reverse=True)]}
app.include_router(router)
