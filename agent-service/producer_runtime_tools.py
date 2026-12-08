"""Producer-only in-memory Mock tools. No HTTP client, credentials or writes."""
from copy import deepcopy
from datetime import date
import re
import time

from agent_runtime import canonical_hash, identifier
from communication_agent import AgentError, validate
from producer_plan_mapper import PlanMapper


class RuntimeFault(AgentError):
    def __init__(self, code):
        super().__init__(code, 'Producer offline runtime stopped: ' + code)


def guard(condition, code):
    if not condition:
        raise RuntimeFault(code)


class ProducerMockTools:
    """Fixture-bound responses, not a fake live Backend or a retrieval engine.

    B12 ignores lexical relevance: returns the registered query-fixture response.
    Scope, envelope, source/chunk/excerpt provenance are still checked on return.
    """
    SPECS = {
        'get_project': ('B04', 'GET', '/api/v1/projects/{id}', 'GetProjectArgs', 'Success_ProjectDetail_'),
        'get_project_emails': ('B06', 'GET', '/api/v1/projects/{id}/emails', 'GetEmailsArgs', 'Success_Page_Email__'),
        'search_evidence': ('B12', 'POST', '/api/v1/rag/search', 'SearchEvidenceArgs', 'Success_SearchResponse_'),
        'get_rates': ('B13', 'GET', '/api/v1/rates', 'GetRatesArgs', 'Success_Items_Rate__'),
    }

    def __init__(self, producer_input, backend):
        self.input = deepcopy(producer_input)
        # Only response envelopes accepted, never expected_output or a whole scenario.
        guard(set(backend) == {'project_response','emails_response','rag_response'}, 'MOCK_BINDING_INVALID')
        self.backend = deepcopy(backend)
        self.mapper = PlanMapper()
        self.calls, self.blocked, self.returned_rates, self.returned_matches = [], [], [], []
        self.audit=[]
        self._principal=None
        self.deadline=None

    def bind(self,principal,project_id):
        principal.require(project_id,'producer:preview')
        guard(project_id==self.input['project']['project_id'],'SCOPE_MISMATCH')
        self._principal=principal

    def counts(self):
        return dict(requested=len(self.audit),allowed=sum(a['allowed'] for a in self.audit),
                    dispatched=len(self.calls),blocked=len(self.blocked))

    def definitions(self, allowed):
        return [dict(name=n, parameters=deepcopy(self.mapper.producer_schema['$defs'][s[3]]))
                for n,s in self.SPECS.items() if n in allowed and
                not (n=='search_evidence' and self.input['context']['rag_transport']=='disabled')]

    def execute(self,call,*,actor,allowed,call_ids,max_calls,stage='unspecified'):
        started=time.monotonic()
        name=call.name if call.name in (*self.SPECS,'B29','B14','create_review') else '<unregistered>'
        cid=call.call_id if isinstance(call.call_id,str) and re.fullmatch(r'[A-Za-z0-9_.:-]{1,80}',call.call_id) and not call.call_id.startswith(('sk-','ghp_')) else '<redacted>'
        try:digest=canonical_hash(call.arguments)
        except AgentError:digest=None
        record=dict(name=name,call_id=cid,tool_call_id=cid,stage=stage,actor=actor,
                    allowed=False,dispatched=False,reason=None,status='STARTED',request_digest=digest)
        if name=='get_rates' and isinstance(call.arguments,dict):
            if call.arguments.get('kind') in ('crew','equipment'):record['kind']=call.arguments['kind']
            if isinstance(call.arguments.get('as_of'),str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}',call.arguments['as_of']):record['as_of']=call.arguments['as_of']
        self.audit.append(record)
        try:
            guard(self.deadline is None or time.monotonic()<self.deadline,'TIME_LIMIT')
            guard(self._principal is not None,'AUTHORIZATION_REQUIRED')
            self._principal.require(self.input['project']['project_id'],'producer:preview')
            guard(not (call.name=='search_evidence' and self.input['context']['rag_transport']=='disabled'),'RAG_DISABLED')
            return self._execute(call,actor=actor,allowed=allowed,call_ids=call_ids,max_calls=max_calls,record=record)
        except AgentError as exc:
            record.update(reason=exc.code,status='FAIL' if record['dispatched'] else 'BLOCKED')
            raise
        except Exception:
            record.update(reason='TOOL_RESPONSE_INVALID',status='FAIL' if record['dispatched'] else 'BLOCKED')
            raise RuntimeFault('TOOL_RESPONSE_INVALID') from None
        finally:
            record['elapsed_seconds']=time.monotonic()-started
            if not record['dispatched']:self.blocked.append(record)

    def _execute(self, call, *, actor, allowed, call_ids, max_calls, record):
        guard(call.name in self.SPECS and call.name in allowed, 'TOOL_NOT_ALLOWED')
        guard(len(self.calls) < max_calls, 'TOOL_LIMIT')
        try: identifier(call.call_id)
        except AgentError: raise RuntimeFault('CALL_ID_INVALID') from None
        guard(call.call_id not in call_ids, 'CALL_ID_INVALID')
        spec = self.SPECS[call.name]
        try:
            validate(call.arguments, self.mapper.producer_schema, '#/$defs/' + spec[3])
            args=deepcopy(call.arguments)
            if call.name=='search_evidence':
                guard(type(args['top_k']) is int and bool(args['query'].strip()), 'TOOL_ARGUMENT_INVALID')
                args['query']=args['query'].strip()
                args['project_id']=self.input['project']['project_id']
                self.mapper.validate_api(args,'SearchRequest')
            elif call.name=='get_project_emails':
                guard(type(args['limit']) is int and args['cursor'] is None, 'TOOL_ARGUMENT_INVALID')
                guard(args['limit']>=len(self.input['emails']), 'COVERAGE_INCOMPLETE')
            elif call.name=='get_rates':
                date.fromisoformat(args['as_of'])
        except RuntimeFault: raise
        except Exception: raise RuntimeFault('TOOL_ARGUMENT_INVALID') from None
        call_ids.add(call.call_id)
        record.update(operation=spec[0],method=spec[1],allowed=True,dispatched=True,
                    path=spec[2].replace('{id}',self.input['project']['project_id']),
                    actor=actor,transport='memory_mock',request_digest=canonical_hash(args),status='STARTED')
        # No free-text query, email, exception, tokens or model output in shared logs.
        self.calls.append(record)
        try:
            if call.name=='get_project': response=deepcopy(self.backend['project_response'])
            elif call.name=='get_project_emails': response=deepcopy(self.backend['emails_response'])
            elif call.name=='search_evidence': response=deepcopy(self.backend['rag_response'])
            else:
                snapshots=[s for s in self.input['rate_snapshots'] if s['as_of']==args['as_of']]
                guard(len(snapshots)==1, 'RATE_SNAPSHOT_MISSING')
                guard(snapshots[0]['origin'] in ('constructed_mock','recorded_mock'), 'MOCK_PROVENANCE')
                response=deepcopy(snapshots[0]['response'])
                response['data']['items']=[r for r in response['data']['items'] if r['kind']==args['kind']]
            self.mapper.validate_api(response,spec[4])
            guard(response['meta']['schema_version']=='1.1', 'TOOL_RESPONSE_INVALID')
            if call.name=='get_project':
                guard(response['data']==self.input['project'], 'TOOL_SCOPE_MISMATCH')
            elif call.name=='get_project_emails':
                guard(response['data']['items']==self.input['emails'] and response['data']['next_cursor'] is None,
                      'TOOL_SCOPE_MISMATCH')
            elif call.name=='search_evidence':
                matches=response['data']['matches']
                guard(len(matches)<=args['top_k'], 'TOOL_RESPONSE_INVALID')
                registry={(r['source_id'],r['chunk_id']):r for r in self.input['source_registry'] if r['kind']=='rag'}
                seen=set()
                for match in matches:
                    pair=(match['source_id'],match['chunk_id'])
                    guard(pair in registry and pair not in seen,'EVIDENCE_INVALID')
                    seen.add(pair);ref=registry[pair]
                    guard(bool(match['text'].strip()) and ref['excerpt'] in match['text'] and
                          (ref['uri'] is None or ref['uri']==match['uri']),
                          'EVIDENCE_INVALID')
                self.returned_matches.extend(deepcopy(matches))
            else:
                seen=set()
                for rate in response['data']['items']:
                    key=(rate['rate_id'],rate['rate_version'])
                    guard(key not in seen and type(rate['rate_version']) is int,'RATE_INVALID');seen.add(key)
                    guard(rate['synthetic'] is True,'MOCK_PROVENANCE')
                    day=date.fromisoformat(args['as_of'])
                    guard(date.fromisoformat(rate['valid_from'])<=day and
                          (rate['valid_until'] is None or day<=date.fromisoformat(rate['valid_until'])), 'RATE_EXPIRED')
                    self.returned_rates.append(dict(as_of=args['as_of'],rate=deepcopy(rate)))
            record.update(status='PASS',response_digest=canonical_hash(response),backend_request_id=response['meta']['request_id'])
            return response
        except RuntimeFault:
            record['status']='FAIL';raise
        except Exception:
            record['status']='FAIL';raise RuntimeFault('TOOL_RESPONSE_INVALID') from None
