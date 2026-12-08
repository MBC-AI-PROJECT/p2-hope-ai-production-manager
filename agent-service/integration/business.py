"""Backend business boundary, not a replacement for Native Agent generation.

Trusted host supplies recorded human review/transition receipts. HTTP clients
cannot submit approval evidence through the service. Native Producer v0.1
remains blocked by Backend policy; only an already reviewed candidate can run.
"""
import asyncio
from copy import deepcopy
from agent_runtime import canonical_hash, identifier
from .backend import BackendFailure
from .business_handoff import map_business_handoff
from .contracts import IntegrationError, require

class BusinessWorkflow:
    def __init__(self, backend):
        self.backend = backend
        self.cache = {}
        self.lock = asyncio.Lock()

    async def read_project(self, project_id, revision, pricing_date):
        """Bounded first-page read probe; never claims unvisited pages complete."""
        project = await self.backend.call('B04', project_id=project_id,
            resource_id=project_id, expected_revision=revision)
        require(project['data']['revision'] == revision, 'STALE_REVISION')
        require(project['data'].get('synthetic') is True, 'SYNTHETIC_PROJECT_REQUIRED')
        result = {'project':project, 'project_id':project_id,
                  'project_revision':project['data']['revision']}
        for name, operation in [('emails','B06'),('plans','candidateProductionPlanList'),('estimates','B16')]:
            result[name] = await self.backend.call(operation, project_id=project_id,
                resource_id=project_id, params={'limit':100})
        result['rates'] = await self.backend.call('B13', project_id=project_id,
            params={'as_of':pricing_date})
        result['complete_pages'] = all(result[n]['data'].get('next_cursor') is None for n in ('emails','plans','estimates'))
        result['mode'] = getattr(self.backend, 'transport_label', 'mock_contract_test')
        return result

    async def estimate_reviewed(self, recorded, *, key):
        """Trusted API only: not exposed as an approval endpoint in Agent Service."""
        identifier(key, maximum=100)
        digest = canonical_hash(recorded)
        async with self.lock:
            if key in self.cache:
                previous, result = self.cache[key]
                if previous != digest:
                    return {'state':'BLOCKED','error':'IDEMPOTENCY_CONFLICT'}
                return deepcopy(result)
            unknown = {'state':'OUTCOME_UNKNOWN','error':'INTERRUPTED_RECONCILE_BEFORE_RETRY'}
            self.cache[key] = (digest, unknown)
            dispatched = False
            try:
                bundle = deepcopy(recorded)
                pid = bundle['detail_response']['data']['project_id']
                version = bundle['detail_response']['data']['plan_version_id']
                project = await self.backend.call('B04', project_id=pid,resource_id=pid)
                plans = await self.backend.call('candidateProductionPlanList', project_id=pid,
                    resource_id=pid,params={'limit':100})
                require(plans['data']['next_cursor'] is None, 'LATEST_PLAN_NOT_PROVEN')
                versions = plans['data']['items']
                require(bool(versions), 'LATEST_PLAN_NOT_PROVEN')
                latest = max(versions, key=lambda p:p['version'])
                bundle['latest_plan_version_id'] = latest['plan_version_id']
                bundle['detail_response'] = await self.backend.call('candidateProductionPlanDetail',
                    project_id=pid,resource_id=version,plan_version=version)
                bundle['current_project'] = project
                bundle['rates_response'] = await self.backend.call('B13',project_id=pid,
                    params={'as_of':bundle['estimator_inputs']['pricing_date']})
                mapped = map_business_handoff(**bundle)
                # Agent never performs Review or B29; Backend validates the
                # recorded human gate again when handling B14.
                dispatched = True
                created = await self.backend.call('B14',project_id=pid,resource_id=pid,
                    key=key+'-estimate',body=mapped['request'],
                    expected_revision=mapped['gate']['after_revision'])
                document = created['data']
                for field in ('fee_bps','tax_bps'):
                    require(document[field] == mapped['request'][field], 'ESTIMATE_POLICY_MISMATCH')
                require(document['pricing_date'] == bundle['estimator_inputs']['pricing_date'], 'ESTIMATE_POLICY_MISMATCH')
                require(document['project_id'] == pid, 'ESTIMATE_PROJECT_MISMATCH')
                reread = await self.backend.call('B17',project_id=pid,
                    resource_id=document['document_version_id'],document_version=document['document_version_id'],
                    content_hash=document['content_hash'],expected_target_version=document['target_version'])
                for field in ('project_id','document_version_id','target_id','target_version','content_hash','total_krw'):
                    require(document[field] == reread['data'][field], 'ESTIMATE_REREAD_MISMATCH')
                validation = await self.backend.call('B18',project_id=pid,
                    resource_id=document['document_version_id'],key=key+'-validate',
                    body={'expected_target_version':document['target_version'],'content_hash':document['content_hash']},
                    expected_target_version=document['target_version'],
                    document_version=document['document_version_id'],content_hash=document['content_hash'])
                passed = validation['data']['result'] == 'passed' and not validation['data']['errors']
                result = {'state':'HUMAN_APPROVAL_REQUIRED' if passed else 'BLOCKED',
                    'error':None if passed else 'BACKEND_VALIDATION_FAILED',
                    'mode':getattr(self.backend,'transport_label','mock_contract_test'),
                    'selected_option_id':mapped['gate']['selected_option_id'],
                    'project_revision':mapped['gate']['after_revision'],
                    'document':deepcopy(document),'validation':validation,
                    'human_approval':{'approved':False,'execution_enabled':False,'backend_approval_id':None},
                    'gate':mapped['gate'],'limitations':mapped['limitations'],
                    'verification_source':'Backend B18 response; not original Mock-only Verification Runtime',
                    'durability':'PROCESS_LOCAL_RESULT_CACHE_WITH_EXTERNAL_WRITE_RESERVATION'}
            except asyncio.CancelledError:
                raise
            except (IntegrationError,BackendFailure) as exc:
                result = {'state': 'OUTCOME_UNKNOWN' if dispatched else exc.state,'error':exc.code}
            except Exception:
                result = {'state':'OUTCOME_UNKNOWN' if dispatched else 'BLOCKED','error':'BUSINESS_BOUNDARY_INVALID'}
            self.cache[key] = (digest,deepcopy(result))
            return result
