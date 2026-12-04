"""Separate admitted provider path; original offline Runtime is unchanged."""
import asyncio
from copy import deepcopy
import time
from communication_agent import AgentError
from producer_runtime import ProducerRuntime, RuntimeLimits
from producer_runtime_tools import ProducerMockTools
from producer_live_adapter import ProducerModelAdapter, require, encode


class ProducerPreparedRuntime(ProducerRuntime):
    def __init__(self,model,tools):
        require(type(model) is ProducerModelAdapter,'MODEL_NOT_ALLOWED')
        lim=model.limits
        super().__init__(model,tools,limits=RuntimeLimits(max_model_calls=lim.max_model_calls,max_tool_calls=lim.max_tool_calls,
            model_timeout=lim.request_timeout,active_seconds=lim.active_seconds,max_output_tokens=lim.max_output_tokens,
            max_context_bytes=lim.max_context_bytes,max_output_bytes=lim.max_output_bytes))

    async def run(self,producer_input,host):
        self.started=time.monotonic()
        try:
            require(not self.used,'RUNTIME_ALREADY_USED');self.used=True
            require(type(self.tools) is ProducerMockTools and not self.tools.calls,'MOCK_ONLY')
            require(len(encode(producer_input).encode())<=self.limits.max_context_bytes,'CONTEXT_LIMIT')
            # Admission precedes host Mock dispatch. Model live mode is orthogonal to Backend mock mode.
            self.model.admit(producer_input)
            async with asyncio.timeout(self.limits.active_seconds):
                result=await self._run(deepcopy(producer_input),host)
            require(time.monotonic()-self.started<=self.limits.active_seconds,'TIME_LIMIT')
            result.update(response_origin='LIVE_LLM' if self.model_calls and self.model.kind=='live' else 'STUB_TRANSPORT' if self.model_calls else 'DETERMINISTIC_STOP',
                          live_generation='REVIEW_REQUIRED' if self.model_calls and self.model.kind=='live' else 'NOT_TESTED',
                          provider=self.model.provider,provider_requests=self.model.request_count,usage=deepcopy(self.model.usage),
                          reserved_usd=str(self.model.reserved),live_model_quality='NOT_TESTED')
            return result
        except asyncio.CancelledError:
            if self.model.safety_gate is not None:self.model.safety_gate.halted=True
            self.model.budget.halted=True;raise
        except Exception as exc:
            if self.model.safety_gate is not None:self.model.safety_gate.halted=True
            if self.model.request_count:self.model.budget.halted=True
            code='TIME_LIMIT' if isinstance(exc,TimeoutError) else exc.code if isinstance(exc,AgentError) else 'VALIDATION_FAILED'
            return dict(status='FAIL',error=code,disposition='REVIEW_REQUIRED',can_submit_estimate=False,
                tool_calls=deepcopy(getattr(self.tools,'calls',[])),tool_audit=deepcopy(getattr(self.tools,'audit',[])),
                tool_counts=self.tools.counts() if type(self.tools) is ProducerMockTools else {},
                model_calls=self.model_calls,provider_requests=self.model.request_count,usage=deepcopy(self.model.usage),
                reserved_usd=str(self.model.reserved),elapsed_seconds=time.monotonic()-self.started,live_model_quality='NOT_TESTED')
