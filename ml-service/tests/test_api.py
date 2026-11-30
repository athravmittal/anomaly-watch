from fastapi.testclient import TestClient
from main import app

def test_ml_auth_and_validation(monkeypatch):
 monkeypatch.setenv('ML_SERVICE_KEY','test-key')
 client=TestClient(app)
 assert client.get('/health').status_code==200
 assert client.get('/ml/models').status_code==401
 assert client.get('/ml/models',headers={'X-Service-Key':'test-key'}).status_code==200
 assert client.post('/ml/train',headers={'X-Service-Key':'test-key'},json={'epochs':0}).status_code==422

def test_job_optional_fields_do_not_send_null_error(monkeypatch):
 monkeypatch.setenv('ML_SERVICE_KEY','test-key')
 monkeypatch.setattr('main.submit',lambda *args,**kwargs:{'id':'job-1','kind':'TRAIN','status':'QUEUED','progress':0,'createdAt':'2026-11-03T00:00:00Z'})
 response=TestClient(app).post('/ml/train',headers={'X-Service-Key':'test-key'},json={'epochs':1})
 assert response.status_code==202 and response.json()['status']=='QUEUED'
 assert 'error' not in response.json() and 'result' not in response.json()
