"""Offline test support only. Not a Backend service or production transport."""
from copy import deepcopy
import json

import httpx2

from agent_runtime import canonical_hash
from producer_plan_mapper import PlanValidationError, require


class OfflinePlanSession:
    """Exact save/detail allowlist. Every actual MockTransport invocation is logged.

    Supplied receipt/detail are synthetic responses, not generated human approvals.
    This helper intentionally has no configurable network transport or credentials.
    """
    def __init__(self, mapper, project_id, receipt, detail, *, transport=None):
        require(transport is None, 'External transports are not supported')
        self.mapper, self.project_id = mapper, project_id
        self.receipt, self.detail_response = deepcopy(receipt), deepcopy(detail)
        self.calls, self.blocked = [], []
        self.save_path = '/api/v1/projects/' + project_id + '/production-plans'
        self.detail_path = '/api/v1/production-plans/' + receipt['data']['plan_version_id']
        self._saved = False
        self.client = httpx2.Client(base_url='https://offline.invalid',
                                   transport=httpx2.MockTransport(self._handle), trust_env=False)

    def _handle(self, request):
        body = json.loads(request.content) if request.content else None
        self.calls.append(dict(method=request.method, path=request.url.path, body=body, transport='mock_http'))
        if (request.method, request.url.path) == ('POST', self.save_path):
            self.mapper.validate_api(body, 'SavePlan')
            require(body['producer_result'] == self.detail_response['data']['producer_result'], 'Mock fixture/result mismatch')
            self._saved = True
            return httpx2.Response(201, json=deepcopy(self.receipt))
        if (request.method, request.url.path) == ('GET', self.detail_path):
            require(self._saved, 'Mock save must precede detail')
            return httpx2.Response(200, json=deepcopy(self.detail_response))
        raise PlanValidationError('Unexpected MockTransport request')

    def request(self, method, path, body=None):
        if (method, path) not in (('POST', self.save_path), ('GET', self.detail_path)):
            self.blocked.append(dict(method=method, path=path))
            raise PlanValidationError('Operation outside offline save/detail allowlist')
        response = self.client.request(method, path, json=body) if body is not None else self.client.request(method, path)
        response.raise_for_status()
        return response.json()

    def save(self, request):
        response = self.request('POST', self.save_path, request)
        self.mapper.validate_api(response, 'Success_PlanReceipt_')
        return response

    def detail(self, version_id):
        response = self.request('GET', '/api/v1/production-plans/' + version_id)
        self.mapper.validate_api(response, 'Success_PlanDetail_')
        return response

    def forbidden_counts(self):
        return dict(B29=sum(c['path'].endswith('/transitions') for c in self.calls),
                    B14=sum(c['method'] == 'POST' and c['path'] == '/api/v1/estimates' for c in self.calls),
                    human_review=sum(c['path'].endswith('/reviews') for c in self.calls))

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.client.close()


def native_exchange(mapper, project_id, request):
    """Create explicitly synthetic *test responses*, not expected request data.

    Native official preview fixtures contain no save/detail response. The local
    receipt hash fingerprints the request only and is NOT a Backend content hash.
    No Backend diagnostics, DB, financial rules or human reviews are simulated.
    """
    digest = canonical_hash(request)
    receipt = dict(data=dict(plan_id='MOCK-PLAN-' + digest[:16], plan_version_id='MOCK-PLANV-' + digest[:16],
                             version=request['expected_plan_version'] + 1, content_hash=digest),
                   meta=dict(request_id='mock_req_save', schema_version='1.1'))
    detail = dict(data=dict(**receipt['data'], project_id=project_id, synthetic=True,
                           input_project_revision=request['expected_project_revision'], snapshot_id=request['snapshot_id'],
                           producer_result=deepcopy(request['producer_result']), source_refs=[], review=None,
                           input_current=True, producer_diagnostics=None, source_registry=deepcopy(request['source_registry'])),
                  meta=dict(request_id='mock_req_detail', schema_version='1.1'))
    with OfflinePlanSession(mapper, project_id, receipt, detail) as session:
        saved = session.save(request)
        observed = session.detail(saved['data']['plan_version_id'])
        mapper.verify_saved(project_id=project_id, project_revision=request['expected_project_revision'],
                            save_request=request, save_response=saved, detail_response=observed)
        try:
            mapper.transition_candidate(project_id=project_id, project_revision=request['expected_project_revision'],
                                        latest_plan_version_id=saved['data']['plan_version_id'], save_request=request,
                                        save_response=saved, detail_response=observed, review_response=None,
                                        reason='Offline preview boundary check')
        except PlanValidationError:
            disposition = 'REVIEW_REQUIRED'
        else:
            raise AssertionError('Native preview unexpectedly produced a transition candidate')
        return dict(saved=saved, detail=observed, calls=deepcopy(session.calls),
                    forbidden_calls=session.forbidden_counts(), disposition=disposition,
                    response_origin='LOCAL_SYNTHETIC_TEST_DOUBLE', hash_kind='local_request_fingerprint_not_backend_hash')
