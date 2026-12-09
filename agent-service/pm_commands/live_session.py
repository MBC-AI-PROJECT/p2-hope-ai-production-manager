"""One synthetic inquiry, explicit approval, durable fail-closed experiment ledger.

This is a cost reservation record, NOT persistent Project Memory. No secrets or
customer text are written. Model-access + token-count + generation = at most 3
SDK HTTP operations. One generation only, no retries or fake fallback.
"""
import asyncio
import json
import os
import time
from pathlib import Path
from importlib.metadata import version

from .providers.openai_candidate import ExperimentBudget, OpenAIError, MODEL_ID, safe_error_diagnostics


class LiveSession:
    def __init__(self, path):
        self.path=Path(path)
        self.budget=ExperimentBudget(max_requests=3,max_usd=.50)
        self.lock=asyncio.Lock()
        self.record={'model':MODEL_ID,'http_operations':0,'generation_requests':0,
                     'reserved_usd':'0','actual_estimate_usd':'0','status':'READY',
                     'max_input_tokens':8000,'max_output_tokens':2048,'automatic_retries':0}
        # Existing file (including interrupted run) prevents budget reset on restart.
        with self.path.open('x',encoding='utf-8') as stream:
            json.dump(self.record,stream)

    def save(self):
        with self.path.open('w',encoding='utf-8') as stream:
            json.dump(self.record,stream,indent=2)
            stream.flush();os.fsync(stream.fileno())

    def operation(self):
        if self.record['http_operations']>=3:raise OpenAIError('COST_OR_CALL_LIMIT')
        self.record['http_operations']+=1
        self.save()  # reserve before the network attempt; never refund failures

    async def __call__(self,client,request):
        async with self.lock:
            if self.record['status']!='READY':raise OpenAIError('LIVE_EXPERIMENT_ALREADY_USED')
            self.record['status']='RESERVED'
            # Reserve two full token-priced requests, including a conservative
            # allowance for the counting operation; generation itself is 0.01824.
            reservation=self.budget.reserve(8000,2048)
            self.budget.reserve(8000,2048)
            self.record['reserved_usd']=str(self.budget.reserved_usd)
            self.save()
            started=time.monotonic()
            try:
                if request['model']!=MODEL_ID or request['max_output_tokens']>2048 or request['tool_choice']!='none':
                    raise OpenAIError('LIVE_REQUEST_SCOPE_INVALID')
                self.operation()
                model=await client.models.retrieve(MODEL_ID)
                if model.id!=MODEL_ID:raise OpenAIError('MODEL_ACCESS_MISMATCH')
                count_fields=('model','input','instructions','tools','tool_choice','parallel_tool_calls','reasoning','text')
                self.operation()
                count=await client.responses.input_tokens.count(**{k:request[k] for k in count_fields},truncation='disabled')
                if type(count.input_tokens) is not int or not 0<count.input_tokens<=8000:
                    raise OpenAIError('INPUT_TOKEN_LIMIT')
                self.record['counted_input_tokens']=count.input_tokens
                self.record['generation_requests']=1
                self.record['status']='GENERATION_RESERVED'
                self.operation()
                return reservation
            except BaseException as exc:
                self.record['status']='STOPPED';self.budget.halted=True;self.save()
                self.record['preflight_error']=safe_error_diagnostics(exc)
                if isinstance(exc,OpenAIError):self.record['failure_code']=exc.code
                raise
            finally:
                self.record['preflight_elapsed_ms']=round((time.monotonic()-started)*1000)
                self.save()

    def record_usage(self,usage,metadata):
        self.record.update(usage=usage,provider=metadata,actual_estimate_usd=str(usage['estimated_usd']),status='RESPONSE_RECEIVED')
        self.save()
        if usage['input_tokens']>8000:
            self.budget.halted=True
            raise OpenAIError('INPUT_TOKEN_LIMIT')
        if metadata['response_model']!=MODEL_ID:
            self.budget.halted=True
            raise OpenAIError('MODEL_RESPONSE_MISMATCH')

    def record_outcome(self, execution):
        self.record['execution']=execution
        if self.record['status']=='GENERATION_RESERVED':
            self.record['status']='STOPPED_OR_OUTCOME_UNKNOWN'
        self.save()


def approved_executor():
    # Environment is injected on the approved execution PC; never reads local key files.
    if os.environ.get('P2_PM_LIVE_APPROVED')!='1':raise ValueError('LIVE_NOT_APPROVED')
    if os.environ.get('OPENAI_MODEL')!=MODEL_ID:raise ValueError('MODEL_NOT_APPROVED')
    if not os.environ.get('OPENAI_API_KEY','').strip():raise ValueError('KEY_NOT_CONFIGURED')
    if version('openai')!='3.62.2':raise ValueError('SDK_VERSION_NOT_VERIFIED')
    path=os.environ.get('P2_PM_LIVE_LEDGER')
    if not path:raise ValueError('LIVE_LEDGER_REQUIRED')
    from .communication import CommunicationExecutor
    session=LiveSession(path)
    executor=CommunicationExecutor(mode='openai_live',approved=True,prefetch=True,local_file=None,request_gate=session)
    executor.budget=session.budget
    return executor
