"""Office-message read boundary. Only explicitly injected MockTransport is enabled.

decode_project/decode_messages must unwrap the actual approved Backend envelope.
No undocumented response envelope or pagination is guessed here.
"""
from copy import deepcopy
from hashlib import sha256
from datetime import date, datetime
import httpx2
from agent_runtime import ServiceError, canonical_hash
from .router import CommandRouter, REQUEST_SCHEMA, ID, SUPPORTED

OFFICE_REQUEST_SCHEMA=deepcopy(REQUEST_SCHEMA)
OFFICE_REQUEST_SCHEMA['required'].append('message_id')
OFFICE_REQUEST_SCHEMA['properties']['message_id']=deepcopy(ID)

REQUIREMENT_FIELDS = ('video_type', 'budget_krw', 'shoot_date', 'location_label', 'delivery_date', 'deliverable_spec')
PROJECT_FIELDS = {'project_id', 'title', 'revision', 'status'}


def decode_requirements(payload):
    if not isinstance(payload, dict) or set(payload) - {*REQUIREMENT_FIELDS, 'missing_fields'}:
        raise ValueError('INVALID_OFFICE_REQUIREMENTS')
    values = {field: payload.get(field) for field in REQUIREMENT_FIELDS}
    for field, value in values.items():
        if value is None:
            continue
        if field == 'budget_krw':
            valid = type(value) is int and 0 <= value <= 9_007_199_254_740_991
        else:
            valid = isinstance(value, str) and 0 < len(value) <= 2000 and '\x00' not in value
            if valid and field in ('shoot_date', 'delivery_date'):
                valid = date.fromisoformat(value).isoformat() == value
        if not valid:
            raise ValueError('INVALID_OFFICE_REQUIREMENTS')
    missing = [field for field, value in values.items() if value is None]
    if 'missing_fields' in payload:
        declared = payload['missing_fields']
        if (not isinstance(declared, list) or not all(isinstance(field, str) for field in declared)
                or len(declared) != len(missing) or set(declared) != set(missing)):
            raise ValueError('INVALID_OFFICE_REQUIREMENTS')
    return {**values, 'missing_fields': missing}


def decode_step22_project(payload):
    if not isinstance(payload, dict) or set(payload) not in (PROJECT_FIELDS, PROJECT_FIELDS | {'requirements'}):
        raise ValueError('INVALID_STEP22_PROJECT')
    if not isinstance(payload['title'],str) or not isinstance(payload['status'],str):
        raise ValueError('INVALID_STEP22_PROJECT')
    if 'requirements' in payload:
        return {**payload, 'requirements': decode_requirements(payload['requirements'])}
    return payload

def decode_step22_messages(payload):
    # Verified office_candidate.py returns {items:[...]}, no data/next_cursor envelope.
    if not isinstance(payload,dict) or set(payload)!={'items'}:
        raise ValueError('INVALID_STEP22_MESSAGES')
    return payload['items']

class OfficeMessageReader:
    is_mock=True
    writes_enabled=False
    def __init__(self, *, transport, project_ids, client_authors,
                 decode_project=decode_step22_project, decode_messages=decode_step22_messages):
        if type(transport) is not httpx2.MockTransport: raise ValueError('OFFICE_LIVE_NOT_APPROVED')
        self.project_ids=frozenset(project_ids)
        # Trusted host policy, never populated from a message's claimed author or request JSON.
        self.client_authors={pid:frozenset(authors) for pid,authors in client_authors.items()}
        if set(self.client_authors)!=set(self.project_ids) or any(not authors or any(not isinstance(a,str) or not a for a in authors) for authors in self.client_authors.values()):
            raise ValueError('VERIFIED_CLIENT_AUTHOR_SCOPE_REQUIRED')
        self.decode_project,self.decode_messages=decode_project,decode_messages
        self.client=httpx2.AsyncClient(base_url='https://office.mock.invalid',transport=transport,trust_env=False,timeout=5)

    async def _get(self,project_id,suffix=''):
        if project_id not in self.project_ids: raise ServiceError('FORBIDDEN',403)
        try:
            response=await self.client.get('/api/v1/office/projects/'+project_id+suffix)
            response.raise_for_status()
            return response.json()
        except Exception: raise ServiceError('OFFICE_LOOKUP_FAILED',502) from None

    async def project(self,pid):
        try: value=deepcopy(self.decode_project(await self._get(pid)))
        except ServiceError: raise
        except Exception: raise ServiceError('OFFICE_INVALID_RESPONSE',502) from None
        if not isinstance(value,dict) or value.get('project_id')!=pid: raise ServiceError('PROJECT_MISMATCH',409)
        if type(value.get('revision')) is not int or value['revision']<1: raise ServiceError('OFFICE_INVALID_RESPONSE',502)
        return value

    async def messages(self,pid):
        try: value=deepcopy(self.decode_messages(await self._get(pid,'/messages')))
        except ServiceError: raise
        except Exception: raise ServiceError('OFFICE_INVALID_RESPONSE',502) from None
        # Decoder must return the complete selected project's list, not just an unchecked page.
        if not isinstance(value,list) or len(value)>200: raise ServiceError('OFFICE_INCOMPLETE_CONTEXT',409)
        ids=set()
        for m in value:
            if not isinstance(m,dict) or not {'message_id','project_id','author','created_at','body','project_revision'}<=set(m):
                raise ServiceError('OFFICE_INVALID_RESPONSE',502)
            if m['project_id']!=pid: raise ServiceError('MESSAGE_PROJECT_MISMATCH',409)
            if not isinstance(m['message_id'],str) or not m['message_id'] or m['message_id'] in ids: raise ServiceError('OFFICE_INVALID_RESPONSE',502)
            ids.add(m['message_id'])
            if not isinstance(m['author'],str) or m['author'] not in self.client_authors[pid]:
                raise ServiceError('MESSAGE_AUTHOR_FORBIDDEN',403)
            if not isinstance(m['body'],str) or not m['body'].strip() or len(m['body'])>4000 or not isinstance(m['created_at'],str):
                raise ServiceError('OFFICE_INVALID_RESPONSE',502)
            try:
                if datetime.fromisoformat(m['created_at'].replace('Z','+00:00')).utcoffset() is None: raise ValueError()
            except ValueError: raise ServiceError('OFFICE_INVALID_RESPONSE',502) from None
            if type(m['project_revision']) is not int or m['project_revision']<1: raise ServiceError('OFFICE_INVALID_RESPONSE',502)
        return value

    async def close(self): await self.client.aclose()

class OfficeContextBuilder:
    def __init__(self,reader):
        if not isinstance(reader,OfficeMessageReader): raise ValueError('OFFICE_READER_REQUIRED')
        self.backend=reader

    async def build(self,project_id,revision,*,message_id):
        project=await self.backend.project(project_id)
        messages=await self.backend.messages(project_id)
        current=await self.backend.project(project_id)
        if project['revision']!=revision or current!=project: raise ServiceError('STALE_VERSION',409)
        selected=next((m for m in messages if m['message_id']==message_id),None)
        if selected is None: raise ServiceError('MESSAGE_NOT_FOUND',404)
        # STEP22 SQL projects p.revision AS project_revision; this is CURRENT, not creation revision.
        if selected['project_revision']!=revision: raise ServiceError('MESSAGE_REVISION_INVALID',409)
        # Compatibility-only in-memory representation; never writes the email ledger.
        alias='office_'+sha256(message_id.encode()).hexdigest()
        form = project.get('requirements')
        requirements = deepcopy(form) if form is not None else decode_requirements({})
        compat_project=dict(project_id=project_id,revision=revision,client_id='OFFICE-COMPAT',
            project_family_id=project_id,title='Office message analysis',status='inquiry',synthetic=True,
            requirements=requirements,contract_id=None,contract=None)
        email=dict(email_id=alias,project_id=project_id,source_message_id=message_id,
            sender='office-compat@example.invalid',received_at=selected['created_at'],
            subject=selected['body'],body=selected['body'],synthetic=True)
        context=dict(project_id=project_id,revision=revision,source='office_message_mock' if self.backend.is_mock else 'office_message_http',
            persistence='synthetic_office_fixture' if self.backend.is_mock else 'backend_office',selected_message_id=message_id,
            project_snapshot=project,messages=[deepcopy(selected)],
            requirements={'state': 'CUSTOMER_PROVIDED' if form and any(
                form[field] is not None for field in REQUIREMENT_FIELDS) else 'UNVERIFIED'},
            initial_inquiry={'state':'UNVERIFIED'},additional_customer_responses={'state':'NOT_SELECTED'},
            production_plan={'state':'NOT_CONNECTED'},latest_estimate={'state':'NOT_CONNECTED'},
            approval_history={'state':'NOT_CONNECTED'},backend_execution_history={'state':'NOT_CONNECTED'})
        inputs=dict(project=compat_project,emails=[email],office_context_digest=canonical_hash(context))
        return context,inputs

    async def verify(self,pid,revision,original,*,message_id):
        _,fresh=await self.build(pid,revision,message_id=message_id)
        if canonical_hash(fresh)!=canonical_hash(original): raise ServiceError('CONTEXT_CHANGED',409)

class OfficeCommandRouter(CommandRouter):
    def __init__(self,reader,*,communication=None):
        super().__init__(reader,context_builder=OfficeContextBuilder(reader),request_schema=OFFICE_REQUEST_SCHEMA,
            allowed_tasks=SUPPORTED,communication=communication)

    async def execute(self,request,principal):
        report=await super().execute(request,principal)
        report['message_id']=request.get('message_id')
        report['project_revision']=request.get('expected_project_revision')
        report['input_source']='office_message'
        report['visibility']='ADMIN_INTERNAL'
        if report['status']=='REVIEW_REQUIRED':
            mid=request['message_id']
            report['message_ids']=[mid]; report['source_message_ids']=[mid]
            for evidence in report['source_evidence']:
                evidence.update(source_type='office_message',source_id=mid,json_pointer='/body')
            draft=report['client_questions_draft']['draft']
            draft['recipients']=[]; draft['subject']='Office message question draft'
            report['provenance']['input']='synthetic_office_message' if self.context.backend.is_mock else 'backend_office_message'
            report['analysis_limits']=['Only the selected Office message and the project form are in scope.']
            apply_form_requirements(report)
            from .business_report import present_business_report
            present_business_report(report)
        return report


def apply_form_requirements(report):
    project = report['context']['project_snapshot']
    provided = {field: project.get('requirements', {}).get(field) for field in REQUIREMENT_FIELDS}
    provided = {field: value for field, value in provided.items() if value is not None}
    if not provided:
        return

    confirmed = report['confirmed_conditions']
    conflicts = {}
    for field, value in provided.items():
        report['source_evidence'].append({
            'field': field, 'source_type': 'office_project_requirements',
            'source_id': project['project_id'], 'json_pointer': '/requirements/' + field,
            'excerpt': str(value),
        })
        from_message = confirmed.get(field)
        if from_message is not None and from_message != value:
            conflicts[field] = {'form': value, 'message': confirmed.pop(field)}
        else:
            confirmed[field] = value
    report['requirement_conflicts'] = conflicts
    report['missing_information'] = [field for field in report['missing_information'] if field not in provided]
    draft = report['client_questions_draft']
    draft['questions'] = [question for question in draft['questions'] if question['field'] not in provided]
