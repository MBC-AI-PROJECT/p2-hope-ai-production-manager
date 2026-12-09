"""Generate complete synthetic request/response fixtures from the actual Office ASGI app."""
import asyncio
from copy import deepcopy
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from jsonschema import Draft202012Validator
from test_pm_office import OfficeTests
from pm_commands.office_adapter import OFFICE_REQUEST_SCHEMA
from pm_commands.office_auth import CLAIMS_SCHEMA

async def main():
    folder=ROOT/'pm_commands'
    response_schema=json.loads((folder/'http-response.schema.json').read_text(encoding='utf-8-sig'))
    data=response_schema['properties']['data']
    data['required']+=['message_id','project_revision']
    data['properties'].update(message_id=deepcopy(OFFICE_REQUEST_SCHEMA['properties']['message_id']),project_revision={'type':'integer','minimum':1})
    report=data['properties']['report']['anyOf'][1]
    report['required']+=['message_id','project_revision','input_source','visibility']
    report['properties'].update(message_id=deepcopy(OFFICE_REQUEST_SCHEMA['properties']['message_id']),
        project_revision={'type':'integer','minimum':1},input_source={'const':'office_message'},visibility={'const':'ADMIN_INTERNAL'})
    error_schema={'type':'object','required':['error'],'additionalProperties':False,'properties':{'error':{
        'type':'object','required':['code'],'additionalProperties':False,'properties':{'code':{'enum':[
            'UNAUTHENTICATED','FORBIDDEN','DELEGATION_BINDING_MISMATCH','INVALID_INPUT','INVALID_IDEMPOTENCY_KEY',
            'NOT_FOUND','REQUEST_TIMEOUT','IDEMPOTENCY_CONFLICT','REQUEST_TOO_LARGE','UNSUPPORTED_MEDIA_TYPE',
            'INTERNAL_ERROR','RUN_CAPACITY_EXCEEDED','SERVICE_STOPPING','ORIGIN_FORBIDDEN']}}}}}
    for name,schema in [('office-request.schema.json',OFFICE_REQUEST_SCHEMA),('office-http-response.schema.json',response_schema),
        ('office-error.schema.json',error_schema),('office-actor.schema.json',CLAIMS_SCHEMA)]:
        Draft202012Validator.check_schema(schema)
        (folder/name).write_text(json.dumps(schema,ensure_ascii=False,indent=2),encoding='utf-8')
    cases=[]
    async def case(name,change=None,claims=None):
        helper=OfficeTests(); await helper.asyncSetUp()
        try:
            if change: change(helper)
            request=helper.request
            accepted=await helper.post(**(claims or {}))
            row={'name':name,'request':request,'post_status':accepted.status_code,'post_response':accepted.json()}
            if accepted.status_code==202:
                response=await helper.result(accepted)
                row.update(get_status=response.status_code,get_response=response.json())
                Draft202012Validator(response_schema).validate(accepted.json())
                Draft202012Validator(response_schema).validate(response.json())
            else: Draft202012Validator(error_schema).validate(accepted.json())
            cases.append(row)
        finally: await helper.asyncTearDown()
    await case('analyze_selected_office_message')
    await case('prepare_questions',lambda h:h.request.update(command='prepare_client_questions'))
    await case('client_forbidden',claims={'role':'CLIENT'})
    await case('expired_assertion',claims={'exp':1000})
    await case('stale_revision',lambda h:h.request.update(expected_project_revision=2))
    await case('message_not_found',lambda h:h.request.update(message_id='ABSENT'))
    await case('message_project_mismatch',lambda h:h.app.office_fixture['messages'][1].update(project_id='OTHER'))
    await case('missing_message_id',lambda h:h.request.pop('message_id'))
    await case('wrong_author',lambda h:h.app.office_fixture['messages'][1].update(author='admin'))
    await case('stale_message_revision',lambda h:h.app.office_fixture['messages'][1].update(project_revision=2))
    result={'contract':'office-pm-v1-agent-candidate','scope':'ASGI_MOCK_ONLY','paid_calls':0,'real_backend_calls':0,'cases':cases}
    (folder/'evidence/office-contract-fixtures.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Office schemas and '+str(len(cases))+' complete request/response fixtures validated.')

if __name__=='__main__': asyncio.run(main())
