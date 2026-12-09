import asyncio
import secrets
import unittest
import httpx2
from agent_runtime import ServiceError
from pm_commands.office_app import create_office_mock_app
from pm_commands.office_bridge import OfficeBackendBridge,VerifiedOfficeActor

class OfficeBridgeTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.token=secrets.token_urlsafe(48); self.key=secrets.token_bytes(48)
        self.app=create_office_mock_app(self.token,self.key)
        async def actor(scope):
            # Synthetic host callback, not actual STEP22 cookie/session verification.
            return VerifiedOfficeActor(scope.get('account','admin'),scope.get('verified_role','ADMIN'))
        async def access(actor,pid): return pid=='OFFICE-PRJ-001'
        self.bridge=OfficeBackendBridge(service_token=self.token,signing_key=self.key,resolve_actor=actor,authorize_project=access,
            transport=httpx2.ASGITransport(app=self.app))
        self.request=dict(instruction_id='bridge-1',project_id='OFFICE-PRJ-001',message_id='OFFICE-MSG-002',
            expected_project_revision=3,command='analyze_inquiry')
    async def asyncTearDown(self):
        await self.bridge.close(); await self.app.close()
    async def complete(self):
        status,accepted=await self.bridge.submit({},self.request,'bridge-1')
        self.assertEqual(status,202)
        await asyncio.gather(*list(self.app.tasks))
        return await self.bridge.poll({},self.request['project_id'],accepted['data']['run_id'])
    async def test_backend_helper_to_agent_report(self):
        status,response=await self.complete()
        self.assertEqual(status,200)
        report=response['data']['report']
        self.assertEqual(report['status'],'REVIEW_REQUIRED')
        self.assertEqual(report['visibility'],'ADMIN_INTERNAL')
        self.assertEqual(report['input_source'],'office_message')
        self.assertEqual(report['message_ids'],['OFFICE-MSG-002'])
    async def test_client_cannot_submit_or_poll_admin_report(self):
        status,response=await self.complete()
        rid=response['data']['run_id']
        scope={'verified_role':'CLIENT','account':'client-a','headers':{'X-Role':'ADMIN'}}
        for call in (lambda:self.bridge.submit(scope,self.request,'client'),lambda:self.bridge.poll(scope,'OFFICE-PRJ-001',rid)):
            with self.assertRaises(ServiceError) as raised: await call()
            self.assertEqual(raised.exception.code,'FORBIDDEN')
    async def test_run_owner_project_and_revoked_access(self):
        _,response=await self.complete(); rid=response['data']['run_id']
        for scope,pid in (({'account':'other-admin'},'OFFICE-PRJ-001'),({},'OTHER')):
            with self.assertRaises(ServiceError) as raised: await self.bridge.poll(scope,pid,rid)
            self.assertEqual(raised.exception.code,'FORBIDDEN')
        async def revoked(actor,pid): return False
        self.bridge.authorize_project=revoked
        with self.assertRaises(ServiceError): await self.bridge.poll({},'OFFICE-PRJ-001',rid)
    async def test_duplicate_and_conflict(self):
        _,a=await self.bridge.submit({},self.request,'bridge-1')
        _,b=await self.bridge.submit({},self.request,'bridge-1')
        self.assertEqual(a['data']['run_id'],b['data']['run_id'])
        with self.assertRaises(ServiceError) as raised:
            await self.bridge.submit({},{**self.request,'message_id':'OFFICE-MSG-001'},'bridge-1')
        self.assertEqual(raised.exception.code,'IDEMPOTENCY_CONFLICT')
    async def test_backend_failure_remains_blocked_report(self):
        self.app.router.context.backend.client._transport=httpx2.MockTransport(lambda req:httpx2.Response(500,json={'detail':'Backend error'}))
        _,response=await self.complete()
        self.assertEqual(response['data']['status'],'BLOCKED')
        self.assertEqual(response['data']['report']['errors'],['OFFICE_LOOKUP_FAILED'])
    async def test_agent_transport_failure_sanitized(self):
        def fail(req): raise httpx2.ConnectError('synthetic transport failure')
        self.bridge.client._transport=httpx2.MockTransport(fail)
        with self.assertRaises(ServiceError) as raised: await self.bridge.submit({},self.request,'bridge-1')
        self.assertEqual(raised.exception.code,'AGENT_UNAVAILABLE')
    async def test_report_cross_project_is_not_exposed(self):
        _,response=await self.complete()
        rid=response['data']['run_id']
        self.app.jobs[rid]['report']['project_id']='OTHER'
        with self.assertRaises(ServiceError) as raised: await self.bridge.poll({},'OFFICE-PRJ-001',rid)
        self.assertEqual(raised.exception.code,'AGENT_RESPONSE_MISMATCH')
    async def test_schema_extra_roles_and_legacy_consumers(self):
        with self.assertRaises(ServiceError) as raised:
            await self.bridge.submit({},{**self.request,'role':'ADMIN'},'bridge-1')
        self.assertEqual(raised.exception.code,'INVALID_INPUT')
        from pm_commands.router import REQUEST_SCHEMA
        from jsonschema import Draft202012Validator
        old={k:v for k,v in self.request.items() if k!='message_id'}
        self.assertTrue(Draft202012Validator(REQUEST_SCHEMA).is_valid(old))
        self.assertFalse(Draft202012Validator(REQUEST_SCHEMA).is_valid(self.request))
    async def test_scope_lookup_error_is_sanitized(self):
        async def fail(actor,pid): raise RuntimeError('synthetic private host error')
        self.bridge.authorize_project=fail
        with self.assertRaises(ServiceError) as raised: await self.bridge.submit({},self.request,'bridge-1')
        self.assertEqual(raised.exception.code,'OFFICE_AUTHORIZATION_UNAVAILABLE')

if __name__=='__main__': unittest.main()
