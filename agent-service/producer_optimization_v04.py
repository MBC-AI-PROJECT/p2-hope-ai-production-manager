"""Opt-in V0.4 Producer path. Original schemas and business validation are reused."""
import asyncio
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import re
import time

from communication_agent import AgentError
from producer_live_adapter import ProducerModelAdapter,HTTPTransport,LiveLimits,require,encode
from producer_live_runtime import ProducerPreparedRuntime
from producer_runtime import ProducerRuntime,RuntimeLimits
from producer_runtime_tools import ProducerMockTools

LAYERS={'RUNTIME_MODEL_TIMEOUT':'runtime_model_watchdog','ADAPTER_REQUEST_TIMEOUT':'adapter_request',
 'HTTP_CONNECT_TIMEOUT':'http_connect','HTTP_READ_TIMEOUT':'http_read','HTTP_WRITE_TIMEOUT':'http_write',
 'HTTP_POOL_TIMEOUT':'http_pool','CASE_TIMEOUT':'case','BATCH_TIMEOUT':'batch','TOOL_TIMEOUT':'tool',
 'UPSTREAM_CANCELLED':'upstream_cancel','TIME_LIMIT':'unknown'}
EVENTS={'request_prepare_start','request_prepare_end','reservation_start','reservation_end','http_dispatch_start',
 'headers_received','body_read_end','response_validation_end','request_end','case_end','case_skipped'}

class Trace:
    def __init__(self,case_id):
        # Only local ordinal case labels, never customer IDs or free text.
        self.case_id=case_id if re.fullmatch(r'(?:L03-\d{2}|P\d{2}|case-\d+)',case_id) else 'unknown'
        self.started=time.monotonic();self.index=0;self.deadline=None;self.usage_available=False;self.rows=[]
    def emit(self,event,*,error_code=None,http_status=None,response_kind='unknown',tool_count=0):
        require(event in EVENTS,'TRACE_EVENT_INVALID')
        code=error_code if isinstance(error_code,str) and re.fullmatch(r'[A-Z][A-Z0-9_]{0,60}',error_code) else None
        self.rows.append(dict(event=event,case_id=self.case_id,model_request_index=self.index,
            elapsed_seconds=round(time.monotonic()-self.started,6),
            remaining_deadline=max(0,self.deadline-time.monotonic()) if self.deadline is not None else None,
            timeout_layer=LAYERS.get(code,'unknown'),error_code=code,http_status=http_status if type(http_status) is int else None,
            response_kind=response_kind if response_kind in ('tool','final','unknown') else 'unknown',
            usage_available=self.usage_available,tool_count=tool_count if type(tool_count) is int else 0))

class OptimizedAdapter(ProducerModelAdapter):
    def __init__(self,*,case_id='unknown',timeout_profile='default',**kwargs):
        require(timeout_profile in ('default','request-60-v041'),'TIMEOUT_PROFILE_INVALID')
        super().__init__(**kwargs)
        self.timeout_profile=timeout_profile
        require(self.provider=='openai','V04_PROVIDER_NOT_SUPPORTED')
        ceiling=30
        if timeout_profile=='request-60-v041':
            require(case_id=='L03-01' and self.limits==replace(LiveLimits(),request_timeout=60) and
                    self.budget.max_requests==10 and self.budget.max_usd==3,'TIMEOUT_PROFILE_SCOPE_INVALID')
            if self.safety_gate is not None:
                scope=self.safety_gate.scope
                require(scope.get('timeout_profile')==timeout_profile and scope.get('runtime_version')=='0.4' and
                        scope.get('provider')==self.provider and scope.get('model')==self.model and
                        scope.get('batch_seconds')==240 and
                        [c.get('case_id') for c in scope.get('cases',[])]==['L03-01'],'APPROVAL_SCOPE_INVALID')
            ceiling=60
        require(self.limits.max_model_calls<=5 and self.limits.max_tool_calls<=20 and self.limits.request_timeout<=ceiling and
                self.limits.active_seconds<=120 and self.limits.max_input_tokens<=200000 and self.limits.max_output_tokens<=8192 and
                self.budget.max_requests<=10 and self.budget.max_usd<=3,'V04_LIMIT_INVALID')
        from decimal import Decimal
        require(Decimal(self.limits.case_usd)<=Decimal('1.30'),'V04_LIMIT_INVALID')
        self.trace=Trace(case_id);self.transport.trace=self.trace
        self.progress={};self.final_only=False
    def _payload(self,context,tools,tokens):
        payload=super()._payload(context,tools,tokens)
        payload['parallel_tool_calls']=True
        payload['instructions']+='\n'+Path(__file__).with_name('producer_prompt_v04.txt').read_text(encoding='utf8')
        payload['instructions']+='\nHost-validated progress (coverage is not final business approval): '+encode(self.progress)
        if self.final_only:payload['tool_choice']='none'
        return payload
    async def complete(self,context,tools,*,max_output_tokens):
        try:
            turn=await super().complete(context,tools,max_output_tokens=max_output_tokens)
            require(not (self.final_only and turn.calls),'FINAL_OPPORTUNITY_TOOL_FORBIDDEN')
            self.trace.emit('response_validation_end',response_kind='tool' if turn.calls else 'final',tool_count=len(turn.calls))
            self.trace.emit('request_end',response_kind='tool' if turn.calls else 'final',tool_count=len(turn.calls))
            return turn
        except BaseException as exc:
            self.finished=True;self.budget.halted=True
            if self.safety_gate:self.safety_gate.halted=True
            # Cancellation ownership is classified by the surrounding watchdog/case/batch.
            if not isinstance(exc,asyncio.CancelledError):self.trace.emit('request_end',error_code=getattr(exc,'code','NOT_DETERMINED'))
            raise

class OptimizedRuntime(ProducerRuntime):
    def __init__(self,model,tools):
        require(type(model) is OptimizedAdapter,'MODEL_NOT_ALLOWED')
        lim=model.limits
        super().__init__(model,tools,limits=RuntimeLimits(max_model_calls=lim.max_model_calls,max_tool_calls=lim.max_tool_calls,
            model_timeout=lim.request_timeout,active_seconds=lim.active_seconds,max_output_tokens=lim.max_output_tokens,
            max_context_bytes=lim.max_context_bytes,max_output_bytes=lim.max_output_bytes))
        self.host=None;self.original=None;self.batch_deadline=None
    def tool_deadline(self):
        return min(self.started+self.limits.active_seconds,self.batch_deadline if self.batch_deadline is not None else float('inf'))
    def after_tool(self):
        if self.batch_deadline is not None:require(time.monotonic()<self.batch_deadline,'BATCH_TIMEOUT')
        require(time.monotonic()<self.started+self.limits.active_seconds,'TOOL_TIMEOUT')
    def coverage(self):
        # Conservative available-snapshot envelope, not a claim that unknown future plans are valid.
        needed={(s['as_of'],r['kind']) for s in self.original['rate_snapshots'] for r in s['response']['data']['items']}
        got={(s['as_of'],s['rate']['kind']) for s in self.tools.returned_rates}
        return dict(evidence_available=bool(self.tools.returned_matches),rate_queries_required=len(needed),
                    rate_queries_covered=len(needed & got),ready=bool(self.tools.returned_matches) and bool(needed) and needed<=got)
    async def model_turn(self,context,allowed):
        self.check_host(self.original,self.host)
        require(len(context['messages'])>=2 and all(c['status']=='PASS' for c in self.tools.calls[:2]),'HOST_CONTEXT_REQUIRED')
        tools=[t for t in self.tools.definitions(allowed) if t['name'] not in ('get_project','get_project_emails')]
        trace=self.model.trace;trace.index=self.model_calls;trace.usage_available=False
        coverage=self.coverage()
        self.model.progress=dict(remaining_calls=self.limits.max_model_calls-self.model_calls+1,**coverage)
        self.model.final_only=self.model_calls==self.limits.max_model_calls
        require(not self.model.final_only or coverage['ready'],'FINAL_DEPENDENCIES_MISSING')
        now=time.monotonic();request_end=now+self.limits.model_timeout
        case_end=self.started+self.limits.active_seconds
        batch_end=self.batch_deadline if self.batch_deadline is not None else float('inf')
        deadline=min(request_end,case_end,batch_end)
        self.model.request_deadline=deadline;trace.deadline=deadline
        watchdog=asyncio.timeout_at(deadline)
        try:
            async with watchdog:
                return await self.model.complete(deepcopy(context),tools,max_output_tokens=self.limits.max_output_tokens)
        except TimeoutError:
            code='BATCH_TIMEOUT' if batch_end<=min(request_end,case_end) else 'CASE_TIMEOUT' if case_end<=request_end else 'RUNTIME_MODEL_TIMEOUT'
            trace.emit('request_end',error_code=code);require(False,code)
    async def run(self,producer_input,host):
        self.started=time.monotonic();self.host=host;self.original=deepcopy(producer_input)
        trace=self.model.trace
        case_end=self.started+self.limits.active_seconds
        if self.model.safety_gate:
            self.batch_deadline=self.model.safety_gate.started+self.model.safety_gate.seconds
        deadline=min(case_end,self.batch_deadline if self.batch_deadline is not None else float('inf'))
        code=None
        try:
            require(not self.used,'RUNTIME_ALREADY_USED');self.used=True
            require(type(self.tools) is ProducerMockTools and not self.tools.calls,'MOCK_ONLY')
            require(len(encode(producer_input).encode())<=self.limits.max_context_bytes,'CONTEXT_LIMIT')
            self.model.admit(producer_input)
            async with asyncio.timeout_at(deadline):result=await self._run(deepcopy(producer_input),host)
            require(time.monotonic()<deadline,'BATCH_TIMEOUT' if deadline<case_end else 'CASE_TIMEOUT')
        except asyncio.CancelledError:
            code='BATCH_TIMEOUT' if self.batch_deadline is not None and time.monotonic()>=self.batch_deadline else 'UPSTREAM_CANCELLED'
            self.halt();trace.emit('request_end',error_code=code);trace.emit('case_end',error_code=code);raise
        except Exception as exc:
            if isinstance(exc,TimeoutError):code='BATCH_TIMEOUT' if deadline<case_end else 'CASE_TIMEOUT'
            else:code=getattr(exc,'code','VALIDATION_FAILED')
            if code=='TIME_LIMIT' and any(c.get('reason')=='TIME_LIMIT' for c in getattr(self.tools,'audit',[])):
                code='BATCH_TIMEOUT' if self.batch_deadline is not None and time.monotonic()>=self.batch_deadline else 'TOOL_TIMEOUT'
            self.halt();trace.emit('request_end',error_code=code)
            result=dict(status='FAIL',error=code,disposition='REVIEW_REQUIRED',can_submit_estimate=False,
                tool_calls=deepcopy(getattr(self.tools,'calls',[])),tool_audit=deepcopy(getattr(self.tools,'audit',[])),
                tool_counts=self.tools.counts() if type(self.tools) is ProducerMockTools else {})
        trace.emit('case_end',error_code=code)
        result.update(model_calls=self.model_calls,provider_requests=self.model.request_count,usage=deepcopy(self.model.usage),
            reserved_usd=str(self.model.reserved),elapsed_seconds=time.monotonic()-self.started,
            diagnostics=deepcopy(trace.rows),runtime_version='0.4',live_model_quality='NOT_TESTED',
            response_origin='STUB_TRANSPORT' if self.model.kind=='sdk_mock' else 'LIVE_LLM' if self.model.request_count else 'DETERMINISTIC_STOP')
        if self.model.timeout_profile!='default':result['timeout_profile']=self.model.timeout_profile
        return result
    def halt(self):
        self.model.finished=True;self.model.budget.halted=True
        if self.model.safety_gate:self.model.safety_gate.halted=True
