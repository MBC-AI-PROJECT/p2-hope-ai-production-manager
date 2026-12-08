"""Runtime과 Adapter에서 각각 적용하는 최소 권한."""
from dataclasses import dataclass
from .schema_guard import require

READ = frozenset(('B04', 'B24', 'B27', 'B31', 'B32', 'B21'))
MUTATE = {'draft_invoice': 'B30', 'revise_invoice': 'B33'}


@dataclass(frozen=True)
class Principal:
    actor_id: str
    scopes: frozenset
    workflows: frozenset

    def authorize(self, request, operation=None):
        require((request['project_id'], request['contract_id']) in self.scopes, 'PRINCIPAL_SCOPE_DENIED', 'REJECTED')
        require(request['workflow'] in self.workflows, 'WORKFLOW_DENIED', 'REJECTED')
        require(request['mode'] == 'mock', 'MODE_DENIED', 'REJECTED')
        if operation is not None:
            require(operation in READ or operation == MUTATE.get(request['workflow']), 'TOOL_DENIED', 'REJECTED')
