"""Filesystem storage is replaceable; job metadata survives restarts."""
import json
import os
import uuid
from pathlib import Path
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
from functools import wraps
from threading import RLock

DATA = Path(os.getenv('DATA_DIR', '../data')).resolve()
ARTIFACTS = Path(os.getenv('ARTIFACT_DIR', 'artifacts')).resolve()
for p in (DATA / 'raw', DATA / 'processed', ARTIFACTS / 'jobs', ARTIFACTS / 'models'):
    p.mkdir(parents=True, exist_ok=True)
TORCH_LOCK=RLock()
def serialized(operation):
    @wraps(operation)
    def run(*args,**kwargs):
        with TORCH_LOCK:return operation(*args,**kwargs)
    return run

POOL = ThreadPoolExecutor(max_workers=1, thread_name_prefix='ml-job')

def now():
    return datetime.now(timezone.utc).isoformat()

def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    temp.write_text(json.dumps(value, allow_nan=False))
    temp.replace(path)

def read(path):
    return json.loads(Path(path).read_text())

def dataset_path(dataset_id):
    if not dataset_id or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_' for c in dataset_id):
        raise ValueError('Invalid dataset identifier')
    return DATA / 'processed' / f'{dataset_id}.json'

def job(job_id):
    if not job_id.replace('-', '').isalnum():
        raise ValueError('Invalid job identifier')
    return read(ARTIFACTS / 'jobs' / f'{job_id}.json')

def submit(kind, operation, **kwargs):
    job_id = str(uuid.uuid4())
    path = ARTIFACTS / 'jobs' / f'{job_id}.json'
    state = {'id': job_id, 'kind': kind, 'status': 'QUEUED', 'progress': 0, 'createdAt': now()}
    save(path, state)
    def run():
        def progress(value, detail=''):
            state.update(progress=round(value, 3), detail=detail)
            save(path, state)
        try:
            state.update(status='RUNNING', startedAt=now()); save(path, state)
            result = operation(progress=progress, **kwargs)
            state.update(status='COMPLETED', progress=1, result=result, completedAt=now())
        except Exception as exc:
            import logging
            logging.exception('ML job %s failed', job_id)
            state.update(status='FAILED', error=str(exc), completedAt=now())
        save(path, state)
    POOL.submit(run)
    return state.copy()

# Interrupted work is explicit, never reported as completed after a restart.
for path in (ARTIFACTS / 'jobs').glob('*.json'):
    state = read(path)
    if state['status'] in ('RUNNING', 'QUEUED'):
        state.update(status='FAILED', error='Service restarted; submit a new job')
        save(path, state)
