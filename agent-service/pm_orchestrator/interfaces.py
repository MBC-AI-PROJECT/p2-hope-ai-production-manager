"""Explicit PM boundary; structural capability does not confer live authorization."""
from typing import Protocol, runtime_checkable


@runtime_checkable
class BackendReader(Protocol):
    def read(self, project_id: str) -> dict: ...


@runtime_checkable
class Dispatcher(Protocol):
    def dispatch(self, agent: str, payload: dict) -> dict: ...


def dispatch_state(result):
    if type(result) is not dict:
        raise ValueError('INVALID_DISPATCH_RESULT')
    status = result.get('status')
    states = {'draft_task_received': 'accepted', 'production_task_received': 'accepted',
              'estimate_task_received': 'accepted', 'ACCEPTED': 'accepted',
              'REVIEW_REQUIRED': 'review_required', 'BLOCKED': 'blocked',
              'OUTCOME_UNKNOWN': 'unknown', 'DONE': 'done'}
    if status not in states:
        raise ValueError('INVALID_DISPATCH_STATUS')
    return states[status]
