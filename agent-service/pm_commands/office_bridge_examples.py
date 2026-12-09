"""Actual Backend-helper -> Agent Mock ASGI request/response evidence, no credentials."""
import asyncio
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from agent_runtime import ServiceError
from test_pm_office_bridge import OfficeBridgeTests

async def main():
    helper=OfficeBridgeTests(); await helper.asyncSetUp()
    try:
        status,accepted=await helper.bridge.submit({},helper.request,'bridge-1')
        await asyncio.gather(*list(helper.app.tasks))
        get_status,report=await helper.bridge.poll({},helper.request['project_id'],accepted['data']['run_id'])
        cases=[dict(name='normal',request=helper.request,post_status=status,post_response=accepted,get_status=get_status,get_response=report)]
        for name,scope,pid in [('client_report_blocked',{'verified_role':'CLIENT','account':'client-a'},helper.request['project_id']),
            ('different_admin_owner_blocked',{'account':'another-admin'},helper.request['project_id']),('different_project_blocked',{},'OTHER')]:
            try:
                await helper.bridge.poll(scope,pid,accepted['data']['run_id'])
                raise AssertionError('EXPECTED_DENIAL')
            except ServiceError as e:
                assert e.code=='FORBIDDEN'
                cases.append(dict(name=name,http_status=e.http_status,response={'error':{'code':e.code}}))
        result=dict(scope='BACKEND_HELPER_AND_AGENT_ASGI_MOCK_NOT_REAL_OFFICE_SESSION',real_backend_calls=0,paid_calls=0,cases=cases)
        (ROOT/'pm_commands/evidence/step05-bridge-fixtures.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        print('Backend helper fixtures generated: normal report and 3 access denials.')
    finally: await helper.asyncTearDown()

if __name__=='__main__': asyncio.run(main())
