"""Mock transport with the verified STEP22 flat project and {items} message envelopes."""
from copy import deepcopy
from pathlib import Path
import os
import httpx2
from .office_adapter import OfficeMessageReader, OfficeCommandRouter
from .office_auth import OfficeAuthorizer
from .http_api import PMHTTPApp

def fixture():
    return {'project':{'project_id':'OFFICE-PRJ-001','title':'합성 Office 문의','status':'inquiry','revision':3},'messages':[
        {'message_id':'OFFICE-MSG-001','project_id':'OFFICE-PRJ-001','author':'client-a',
         'created_at':'2026-12-09T00:00:00Z','body':'이전 문의, 희망 예산 999원','project_revision':3},
        {'message_id':'OFFICE-MSG-002','project_id':'OFFICE-PRJ-001','author':'client-a',
         'created_at':'2026-12-09T01:00:00Z','body':'[합성 문의] 기업 홍보영상 제작\n장소 SYNTH-SET-001, 희망 예산 5000000원입니다.','project_revision':3}]}

def create_office_mock_app(service_token,signing_key,*,data=None,clock=None):
    data=deepcopy(data if data is not None else fixture())
    calls=[]
    def handle(request):
        calls.append({'method':request.method,'path':request.url.path})
        base='/api/v1/office/projects/'+data['project']['project_id']
        if request.method=='GET' and request.url.path==base:
            return httpx2.Response(200,json=deepcopy(data['project']))
        if request.method=='GET' and request.url.path==base+'/messages':
            return httpx2.Response(200,json={'items':deepcopy(data['messages'])})
        return httpx2.Response(404,json={'error':{'code':'NOT_FOUND'}})
    reader=OfficeMessageReader(transport=httpx2.MockTransport(handle),project_ids={data['project']['project_id']},
        client_authors={data['project']['project_id']:{'client-a'}})
    authorizer=OfficeAuthorizer(service_token,signing_key,**({'clock':clock} if clock else {}))
    app=PMHTTPApp(OfficeCommandRouter(reader),authorize=authorizer)
    app.close_backend=reader.close
    app.office_fixture=data; app.office_calls=calls
    return app

def from_env():
    names={'P2_PM_SERVICE_TOKEN','P2_PM_ACTOR_HMAC_KEY'}
    values={}
    path=Path(__file__).resolve().parents[2]/'.env.pm.office.local'
    if path.exists():
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            if not line.strip() or line.lstrip().startswith('#'): continue
            name,sep,value=line.partition('=')
            if not sep or name not in names or name in values: raise ValueError('INVALID_OFFICE_AUTH_FILE')
            values[name]=value.strip()
    values.update({n:os.environ[n] for n in names if n in os.environ})
    if set(values)!=names: raise ValueError('OFFICE_AUTH_CONFIGURATION_REQUIRED')
    return create_office_mock_app(values['P2_PM_SERVICE_TOKEN'],values['P2_PM_ACTOR_HMAC_KEY'].encode('utf-8'))
