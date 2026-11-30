import json
from app.core import DATA,dataset_path,read
from app.preprocessing.pipeline import process
from app.schemas import ProcessRequest

def test_csv_chunks_duplicates_invalid_field_map_and_labels():
 folder=DATA/'raw'/'pytest';folder.mkdir(exist_ok=True)
 path=folder/'logon.csv';path.write_text('who,when,activity,pc,label\nA,2026-10-01 09:00,Logon,PC1,0\nA,2026-10-01 09:00,Logon,PC1,0\nA,invalid,Logon,PC1,0\nB,2026-10-01 09:00,Logon,PC2,1\n')
 request=ProcessRequest(datasetId='pytest-ingest',files=['pytest/logon.csv'],fieldMap={'timestamp':'when','userId':'who'})
 result=process(request,lambda *_:None)
 assert result['report']['accepted']==2 and result['report']['duplicates']==1 and result['report']['invalid']==1
 sessions=read(dataset_path('pytest-ingest'))['sessions'];assert len(sessions)==2
 assert all('label' not in e for s in sessions for e in s['events'])
 path.unlink();folder.rmdir();dataset_path('pytest-ingest').unlink()
