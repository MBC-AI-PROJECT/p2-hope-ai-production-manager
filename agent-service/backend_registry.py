"""HTTP-backed read-only model tools, reusing the existing Harness guardrails."""
from backend_adapter import BackendError
from communication_harness import ToolRegistry


class HttpToolRegistry(ToolRegistry):
    def __init__(self, request, backend, schemas):
        super().__init__(request, {}, schemas)
        self.backend = backend
        self.last_error = None

    async def invoke(self, call):
        # Validate tool and project before any external read. Writes are never declared.
        self.check(call)
        self.last_error = None
        key, query = {'get_project': ('project_response', self.backend.get_project),
                      'get_project_emails': ('emails_response', self.backend.get_project_emails)}[call.name]
        try:
            self.inputs[key] = await query(call.arguments['project_id'])
        except BackendError as error:
            self.last_error = error
            raise
        # Reuse project revision, source ownership, synthetic-data and injection checks.
        # Only validated successful responses enter self.retrieved or the model context.
        return await super().invoke(call)
