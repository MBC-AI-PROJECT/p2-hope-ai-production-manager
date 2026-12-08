"""Explicitly injected offline data and recording-only agent adapters."""
from copy import deepcopy


class MockCommunicationAdapter:
    def receive(self, payload):
        return {'status': 'draft_task_received', 'email_sent': False}


class MockProducerAdapter:
    def receive(self, payload):
        return {'status': 'production_task_received'}


class MockEstimatorAdapter:
    def receive(self, payload):
        return {'status': 'estimate_task_received', 'b14_called': False}


class MockDispatcher:
    def __init__(self):
        self.calls = []
        self.fail_agent = None
        self.adapters = {'communication': MockCommunicationAdapter(), 'producer': MockProducerAdapter(),
                         'estimator': MockEstimatorAdapter()}

    def dispatch(self, agent, payload):
        call = {'agent': agent, 'payload': deepcopy(payload), 'result': None}
        self.calls.append(call)
        if self.fail_agent == agent:
            raise RuntimeError('Injected uncertain dispatch outcome')
        result = self.adapters[agent].receive(deepcopy(payload))
        call['result'] = deepcopy(result)
        return result

    def counts(self):
        return {agent: sum(c['agent'] == agent for c in self.calls) for agent in self.adapters}


class MockBackendAdapter:
    """A fixture ledger, not an implementation of Backend transitions or approvals.

    Only the scenario/test driver changes these injected records. The PM reads copies.
    request/response linkage is trusted adapter provenance, not a browser assertion.
    """
    def __init__(self, snapshot):
        self.current = deepcopy(snapshot)
        self.clarification = None
        self.producer_result = None
        self.plan = None
        self.review_binding = None
        self.transition = None
        self.reads = []

    def read(self, project_id):
        self.reads.append(project_id)
        if self.current['project']['project_id'] != project_id:
            raise ValueError('PROJECT_MISMATCH')
        return deepcopy({'current': self.current, 'clarification': self.clarification,
                         'producer_result': self.producer_result, 'plan': self.plan,
                         'review_binding': self.review_binding, 'transition': self.transition})

    def answer(self, shoot_date):
        """Scenario-driver injection of an already saved answer and planning snapshot."""
        previous = deepcopy(self.current)
        p = self.current['project']
        p['revision'] += 1
        p['status'] = 'planning'
        p['requirements']['shoot_date'] = shoot_date
        p['requirements']['missing_fields'] = []
        self.current['snapshot_id'] = 'SYNTH-SNAPSHOT'
        self.current['source_refs'] = ['SYNTH-INQUIRY', 'SYNTH-ANSWER']
        self.clarification = {'answer_id': 'SYNTH-ANSWER', 'project_id': p['project_id'],
                              'previous_snapshot_id': previous['snapshot_id'],
                              'snapshot_id': self.current['snapshot_id'],
                              'project_revision': p['revision'], 'text': shoot_date}
