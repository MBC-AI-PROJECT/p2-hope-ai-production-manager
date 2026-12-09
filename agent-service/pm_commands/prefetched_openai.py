"""Host-prefetches the two existing read tools before one Structured Output request."""
from copy import deepcopy
import json
from model_adapter import ModelTurn, ToolCall
from .providers.openai_candidate import OpenAIAdapter

class PrefetchedOpenAIAdapter(OpenAIAdapter):
    async def complete(self, context, tools, *, max_output_tokens):
        if self.prefix is None:
            if context['messages']:
                raise ValueError('INVALID_INITIAL_CONTEXT')
            self.prefix = {k: deepcopy(context[k]) for k in ('request','system','output_schema')}
            self.prefix['tools'] = deepcopy(tools)
            self.history = [{'role':'user','content':json.dumps({'task':'Analyze the synthetic inquiry with the supplied read-only project context.','request':context['request']})}]
            calls = [ToolCall('host_project','get_project',{'project_id':context['request']['project_id']}),
                     ToolCall('host_emails','get_project_emails',{'project_id':context['request']['project_id']})]
            self.history += [{'type':'function_call','call_id':c.call_id,'name':c.name,'arguments':json.dumps(c.arguments)} for c in calls]
            self.pending = calls
            return ModelTurn(calls=calls)
        return await super().complete(context, tools, max_output_tokens=max_output_tokens)
