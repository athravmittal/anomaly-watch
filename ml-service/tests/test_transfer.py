from datetime import datetime,timedelta
from app.preprocessing.demo import generate
from app.transfer_learning.experiment import experiment
from app.schemas import TransferRequest
from app.core import ARTIFACTS

def test_real_transfer_experiment_is_calendar_causal():
 generate()
 result=experiment(TransferRequest(datasetId='demo',epochs=1),lambda *_:None)
 assert result['protocol']=='calendar-causal-v2'
 assert set(result['sourceUsers']).isdisjoint(result['targetUsers'])
 assert datetime.fromisoformat(result['testStart'])-datetime.fromisoformat(result['targetOnboarding'])==timedelta(days=20)
 assert len(result['results'])==6
 assert {(r['day'],r['condition']) for r in result['results']}=={(d,c) for d in (5,10,20) for c in ('scratch','transfer')}
 assert all(r['trainingLoss'] and r['metrics']['sampleCount']>0 for r in result['results'])
 (ARTIFACTS/f"experiment-{result['id']}.json").unlink()
