"""다른 프로세스의 빈 Journal을 실제로 검증한다. 디스크 상태를 만들지 않는다."""
import json
import os
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
events=[]
def audit(event,args):
    if event in ('socket.connect','socket.getaddrinfo','socket.bind'):
        events.append(event);raise RuntimeError('NETWORK_DENIED')
sys.addaudithook(audit)
from finance.synthetic import bundle,principal,request
from finance.mock_adapter import MockAdapter
from finance.schema_guard import canonical_hash
from finance.workflow_engine import FinanceRuntime
mode=sys.argv[1];b=bundle('revision' if mode=='latest' else 'draft')
if mode=='before':b['faults']['B30']='timeout_after_apply'
if mode=='latest':
    v=b['mutations']['B33'];b['documents'][v['document_version_id']]=v;b['pages']['B31']['FIRST']['data']['items'].append(v)
a=MockAdapter(b,canonical_hash(b),principal(),fresh_synthetic_session=mode=='before')
o=FinanceRuntime(a,principal()).run(request(b,'draft_invoice'))
print(json.dumps(dict(pid=os.getpid(),mode=mode,code=o['blocking_issues'][0]['code'],state=(o['receipt_reference'] or {}).get('state'),
                     mutations=sum(x['decision']=='MOCK_MUTATION' for x in a.ledger),monitored_socket_events=len(events),output=o)))
