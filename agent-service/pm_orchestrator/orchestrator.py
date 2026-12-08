"""Fail-closed, single-process PM orchestration with explicit B29 provenance."""
from copy import deepcopy
from threading import RLock
from uuid import uuid4
from jsonschema.exceptions import ValidationError
from agent_runtime import MemoryRunStore, Principal, ServiceError, canonical_hash, identifier
from .adapters import MockBackendAdapter, MockDispatcher
from .contracts import complete, fingerprint, validate
from .interfaces import BackendReader, Dispatcher, dispatch_state


class GateError(Exception):
    pass


def require(condition, code):
    if not condition:
        raise GateError(code)


class PMOrchestrator:
    def __init__(self, backend, dispatcher, principal, *, mode='mock'):
        if mode not in ('mock', 'integration_fixture'):
            raise ValueError('LIVE_MODE_NOT_APPROVED')
        if mode == 'mock' and (type(backend) is not MockBackendAdapter or type(dispatcher) is not MockDispatcher):
            raise ValueError('OFFLINE_MOCK_REQUIRED')
        if not isinstance(backend, BackendReader) or not isinstance(dispatcher, Dispatcher):
            raise ValueError('ADAPTER_INTERFACE_REQUIRED')
        self.mode = mode
        self.backend, self.dispatcher, self.principal = backend, dispatcher, principal
        self.store = MemoryRunStore()
        self.runs = {}
        self.seen = {}
        self.assignments = {}
        self.lock = RLock()

    def _record(self, pid):
        if pid not in self.runs:
            run_id = 'pm_' + uuid4().hex
            self.runs[pid] = run_id
            self.store.create({'run_id': run_id, 'project_id': pid, 'workflow': 'pm_local',
                               'mode': 'demo', 'status': 'idle', 'revision': 0,
                               'reason': None, 'next_action': None, 'events': [], 'checkpoints': {}})
        return self.store.get(self.runs[pid])

    def snapshot(self, pid):
        return self.store.get(self.runs[pid])

    def _log(self, record, event, code, **details):
        record['revision'] += 1
        record['events'].append({'sequence': len(record['events']) + 1,
                                 'event_id': event.get('event_id'), 'event_type': event.get('kind'),
                                 'stage': 'pm_local', 'result_code': code,
                                 'project_id': record['project_id'],
                                 'input_revision': event.get('project_revision'),
                                 'snapshot_id': event.get('snapshot_id'), **deepcopy(details)})
        self.store.put(record)

    def _wait(self, record, event, status, reason, next_action, **details):
        record.update(status=status, reason=reason, next_action=next_action)
        self._log(record, event, reason, next_action=next_action, **details)

    def _dispatch(self, record, event, agent, key, payload):
        assignment_id = canonical_hash([record['project_id'], agent, key])
        existing = self.assignments.get(assignment_id)
        if existing:
            require(existing in ('done', 'accepted', 'review_required', 'blocked'), 'DISPATCH_OUTCOME_UNKNOWN')
            self._log(record, event, 'TASK_DUPLICATE', assignment_id=assignment_id, agent=agent)
            if existing == 'review_required':
                self._wait(record, event, 'waiting_review', 'REVIEW_REQUIRED', 'human review required')
            if existing == 'blocked':
                raise GateError('DISPATCH_BLOCKED')
            return existing
        payload = dict(payload, project_id=record['project_id'], assignment_id=assignment_id,
                       mode='demo', run_id=record['run_id'], event_id=event['event_id'])
        self.assignments[assignment_id] = 'pending'
        record['checkpoints'][assignment_id] = {'state': 'pending', 'agent': agent,
            'snapshot_id': event['snapshot_id'], 'project_revision': event['project_revision']}
        self._log(record, event, 'DISPATCH_STARTED', agent=agent, assignment_id=assignment_id,
                  reason=record['reason'], input_refs=payload)
        try:
            result = self.dispatcher.dispatch(agent, payload)
        except Exception:
            self.assignments[assignment_id] = 'unknown'
            record['checkpoints'][assignment_id]['state'] = 'unknown'
            raise GateError('DISPATCH_OUTCOME_UNKNOWN') from None
        try:
            state = dispatch_state(result)
        except ValueError:
            state = 'unknown'
        self.assignments[assignment_id] = state
        record['checkpoints'][assignment_id]['state'] = state
        self._log(record, event, 'DISPATCH_RECEIVED', agent=agent,
                  assignment_id=assignment_id, result=result)
        require(state != 'unknown', 'DISPATCH_OUTCOME_UNKNOWN')
        if state == 'blocked':
            raise GateError('DISPATCH_BLOCKED')
        if state == 'review_required':
            self._wait(record, event, 'waiting_review', 'REVIEW_REQUIRED', 'human review required')
        return state

    def handle(self, event):
        with self.lock:
            # Reject malformed input before creating a run or touching dedup state.
            try:
                if type(event) is not dict:
                    raise ValueError('event must be an object')
                for field in ('project_id', 'event_id', 'snapshot_id'):
                    identifier(event.get(field))
                if type(event.get('project_revision')) is not int or event['project_revision'] < 1:
                    raise ValueError('invalid revision')
                if event.get('kind') not in ('inquiry', 'clarification', 'producer_result',
                                             'human_review', 'b29_result', 'cancel', 'review_closed'):
                    raise ValueError('invalid event type')
                canonical_hash(event)
            except (ServiceError, TypeError, ValueError):
                return {'status': 'blocked', 'reason': 'INVALID_INPUT',
                        'error': {'code': 'INVALID_INPUT', 'message': 'Invalid PM event'}}
            return self._handle(deepcopy(event))

    def _handle(self, event):
        # Authorization precedes any project lookup or store mutation.
        pid = event.get('project_id')
        try:
            identifier(pid)
            identifier(event.get('event_id'))
            self.principal.require(pid, 'run')
            self.principal.require(pid, 'read')
        except (ServiceError, TypeError):
            return {'status': 'blocked', 'reason': 'FORBIDDEN_OR_INVALID_EVENT'}
        record = self._record(pid)
        try:
            token = (pid, event['event_id'])
            digest = canonical_hash(event)
            if token in self.seen:
                require(self.seen[token] == digest, 'EVENT_ID_CONFLICT')
                self._log(record, event, 'EVENT_DUPLICATE')
                return self.snapshot(pid)
            self.seen[token] = digest
            if record.get('completed_handoff'):
                self._after_handoff(record, event)
                return self.snapshot(pid)
            require(record['status'] != 'cancelled', 'RUN_CANCELLED')
            require(record['status'] != 'outcome_unknown', 'DISPATCH_OUTCOME_UNKNOWN')
            if event['kind'] == 'cancel':
                self._wait(record, event, 'cancelled', 'HUMAN_CANCELLED', 'explicit new run required')
                return self.snapshot(pid)
            if event['kind'] == 'review_closed':
                self._log(record, event, 'WINDOW_CLOSED_NO_DECISION')
                return self.snapshot(pid)
            data = self.backend.read(pid)
            current = data['current']
            project = current['project']
            validate(project, 'Project')
            require(type(event['project_revision']) is int and event['project_revision'] == project['revision'], 'STALE_EVENT')
            require(event['snapshot_id'] == current['snapshot_id'], 'SNAPSHOT_MISMATCH')
            record['input'] = deepcopy(current)
            kind = event['kind']
            if kind in ('inquiry', 'clarification'):
                self._intake(record, event, data)
            elif kind == 'producer_result':
                self._producer(record, event, data)
            elif kind == 'human_review':
                self._wait(record, event, 'waiting_transition', 'B29_RESULT_REQUIRED', 'receive correlated B29 result')
            elif kind == 'b29_result':
                self._estimate(record, event, data)
            else:
                raise GateError('UNKNOWN_EVENT')
        except (GateError, ValidationError, KeyError, ValueError, TypeError, ServiceError) as exc:
            code = str(exc) if isinstance(exc, GateError) else 'INVALID_INPUT_OR_ADAPTER_RESULT'
            if record['status'] != 'cancelled' and not record.get('completed_handoff'):
                self._wait(record, event, 'outcome_unknown' if code == 'DISPATCH_OUTCOME_UNKNOWN' else 'blocked', code, 'verify evidence; no automatic retry')
            else:
                self._log(record, event, code)
        except Exception:
            # Preserve a safe failure record without raw provider text or secrets.
            if record.get('completed_handoff'):
                self._log(record, event, 'ADAPTER_OR_INTERNAL_ERROR', completed_handoff_preserved=True)
            else:
                self._wait(record, event, 'blocked', 'ADAPTER_OR_INTERNAL_ERROR', 'inspect adapter; no automatic retry')
        return self.snapshot(pid)

    def _after_handoff(self, record, event):
        # Completion belongs to a specific work item, not all future project work.
        # A resume contract is not yet agreed: record new work for review only.
        completed = record['completed_handoff']
        current = self.backend.read(record['project_id'])['current']
        validate(current['project'], 'Project')
        require(current['project']['project_id'] == record['project_id'], 'PROJECT_MISMATCH')
        changed = (current['current_plan_version_id'] != completed['plan_version_id']
                   or fingerprint(current) != completed['input_fingerprint'])
        self._log(record, event,
                  'NEW_WORK_RESUME_REVIEW_REQUIRED' if changed else 'COMPLETED_HANDOFF_EVENT_IGNORED',
                  completed_handoff_preserved=True, resume_review_required=changed,
                  completed_plan_version_id=completed['plan_version_id'],
                  observed_plan_version_id=current['current_plan_version_id'],
                  observed_snapshot_id=current['snapshot_id'],
                  observed_input_fingerprint=fingerprint(current))

    def _intake(self, record, event, data):
        s = data['current']; p = s['project']
        require(p['status'] in ('inquiry', 'needs_info', 'planning'), 'PROJECT_STATUS_BLOCKED')
        missing = complete(p)
        if event['kind'] == 'clarification' or (record.get('clarification_pending') and not missing):
            answer = data['clarification']
            require(bool(answer) and bool(answer.get('text', '').strip()) and bool(answer.get('answer_id')), 'ANSWER_REQUIRED')
            require(answer['project_id'] == p['project_id'] and answer['snapshot_id'] == s['snapshot_id']
                    and answer['project_revision'] == p['revision'], 'ANSWER_REFERENCE_MISMATCH')
            require(record.get('waiting_snapshot') == answer['previous_snapshot_id'], 'ANSWER_ORIGIN_MISMATCH')
            identifier(answer['answer_id'])
            require(answer['answer_id'] in s['source_refs'], 'ANSWER_REFERENCE_MISMATCH')
            require(type(answer['project_revision']) is int
                    and answer['project_revision'] > record.get('waiting_revision', p['revision']),
                    'ANSWER_REFERENCE_MISMATCH')
            require(not missing, 'REQUIREMENTS_INCOMPLETE')
        if missing:
            record['waiting_snapshot'] = s['snapshot_id']
            record['waiting_revision'] = p['revision']
            record['clarification_pending'] = True
            self._wait(record, event, 'waiting_clarification', 'MISSING_REQUIREMENTS', 'receive saved customer answer', missing=missing)
            self._dispatch(record, event, 'communication', [p['revision'], fingerprint(s), missing],
                           {'task': 'clarification_draft', 'project_revision': p['revision'],
                            'snapshot_id': s['snapshot_id'], 'requirements': p['requirements'], 'missing_fields': missing})
        else:
            require(p['status'] == 'planning', 'BACKEND_PLANNING_REQUIRED')
            self._wait(record, event, 'waiting_producer', 'REQUIREMENTS_READY', 'receive Producer result')
            self._dispatch(record, event, 'producer', [p['revision'], fingerprint(s)],
                           {'task': 'production_plan', 'project_revision': p['revision'],
                            'snapshot_id': s['snapshot_id'], 'source_refs': s['source_refs'], 'requirements': p['requirements']})
            record['clarification_pending'] = False
            self.store.put(record)

    def _producer(self, record, event, data):
        outcome = data['producer_result']
        require(bool(outcome), 'PRODUCER_RESULT_REQUIRED')
        # EXPECTED fixtures are explicit mock adapter inputs, never actual B29 success.
        disposition = outcome['expected_disposition']
        validate(outcome['request'], 'SavePlan')
        result = outcome['request']['producer_result']
        project = data['current']['project']
        require(result.get('project_id', project['project_id']) == project['project_id'], 'PRODUCER_PROJECT_MISMATCH')
        require(outcome['request']['expected_project_revision'] == project['revision'], 'PRODUCER_REVISION_MISMATCH')
        require(outcome['request']['snapshot_id'] == data['current']['snapshot_id'], 'PRODUCER_SNAPSHOT_MISMATCH')
        if self.mode == 'integration_fixture':
            matches = [key for key, checkpoint in record['checkpoints'].items()
                       if checkpoint['agent'] == 'producer'
                       and checkpoint['snapshot_id'] == event['snapshot_id']
                       and checkpoint['project_revision'] == event['project_revision']]
            require(len(matches) == 1, 'PRODUCER_ASSIGNMENT_REQUIRED')
            key = matches[0]
            require(self.assignments[key] in ('accepted', 'review_required'), 'PRODUCER_ASSIGNMENT_STATE_INVALID')
            require(disposition in ('REVIEW_REQUIRED', 'BLOCKED'), 'PRODUCER_DISPOSITION_INVALID')
            self.assignments[key] = 'review_required' if disposition == 'REVIEW_REQUIRED' else 'blocked'
            record['checkpoints'][key]['state'] = self.assignments[key]
        receipt = outcome.get('save_receipt')
        if receipt is not None:
            validate(receipt, 'PlanReceipt')
            record['plan'] = deepcopy(receipt)
        else:
            record.pop('plan', None)
        blockers = result.get('handoff', {}).get('blockers', result.get('blockers', []))
        self._wait(record, event, 'blocked' if disposition == 'BLOCKED' else 'waiting_review', disposition, 'human review and Backend validation required',
                   fixture_id=outcome.get('case_id'), backend_disposition=disposition,
                   producer_decision=result.get('decision'), blockers=blockers, plan=receipt,
                   input_project_revision=outcome['request']['expected_project_revision'])

    def _estimate(self, record, event, data):
        s = data['current']; p = s['project']
        plan = data['plan']; binding = data['review_binding']; transition = data['transition']
        require(bool(plan) and bool(binding), 'REVIEW_RECORD_REQUIRED')
        validate(plan, 'PlanDetail')
        review = plan['review']
        require(bool(review), 'REVIEW_RECORD_REQUIRED')
        require(plan['project_id'] == p['project_id'] == binding['project_id'], 'REVIEW_PROJECT_MISMATCH')
        require(s['current_plan_version_id'] == plan['plan_version_id'] == review['plan_version_id']
                == binding['plan_version_id'], 'PLAN_VERSION_MISMATCH')
        require(review['decision'] == binding['decision'] == 'accepted', 'REVIEW_NOT_ACCEPTED')
        selected_option = review['selected_option_id']
        require(selected_option in ('A', 'B') and selected_option == binding['selected_option_id'], 'OPTION_NOT_ACCEPTED')
        require(selected_option in {option['option_id'] for option in plan['producer_result']['options']}, 'OPTION_NOT_IN_PLAN')
        require(bool(review['reviewed_by']) and bool(review['reviewed_at']), 'HUMAN_REVIEW_REQUIRED')
        require(review['review_id'] == binding['review_id'], 'REVIEW_ID_MISMATCH')
        require(plan['content_hash'] == binding['content_hash'], 'CONTENT_HASH_MISMATCH')
        require(plan['input_current'] is True and binding['input_fingerprint'] == fingerprint(s), 'PRODUCTION_INPUT_CHANGED')
        require(plan['snapshot_id'] == s['snapshot_id'], 'PLAN_SNAPSHOT_MISMATCH')
        require(bool(transition), 'B29_RESULT_REQUIRED')
        identifier(event.get('result_ref'))
        identifier(transition.get('result_ref'))
        response = transition['response']
        if 'error' in response:
            raise GateError(response['error']['code'])
        validate(response, 'Success_Project_')
        request = transition['request']; before = transition['before']
        validate(request, 'ProjectTransition')
        validate(before, 'Project')
        require(transition['operation'] == 'B29' and transition['method'] == 'POST'
                and transition['path'] == '/api/v1/projects/' + p['project_id'] + '/transitions', 'B29_REQUEST_MISMATCH')
        require(bool(transition['request_id']) and transition['request_id'] == response['meta']['request_id']
                and transition['result_ref'] == event['result_ref'], 'B29_CORRELATION_MISSING')
        require(transition['project_id'] == p['project_id'] == before['project_id'] == response['data']['project_id'], 'B29_PROJECT_MISMATCH')
        require(request['plan_version_id'] == plan['plan_version_id'] and request['plan_review_id'] == review['review_id'], 'B29_REVIEW_MISMATCH')
        require(type(request['expected_revision']) is int and request['expected_revision'] == before['revision']
                == plan['input_project_revision'] == binding['project_revision'], 'B29_REVISION_MISMATCH')
        require(before['status'] == 'planning' and request['to_status'] == 'estimating'
                and response['data']['status'] == p['status'] == 'estimating', 'TRANSITION_NOT_CONFIRMED')
        require(p['revision'] == response['data']['revision'] == before['revision'] + 1, 'B29_REVISION_MISMATCH')
        require(p == response['data'] and before['requirements'] == p['requirements'] and not complete(p), 'PRODUCTION_INPUT_CHANGED')
        self._wait(record, event, 'handed_off', 'HUMAN_REVIEW_AND_B29_VERIFIED', 'Estimator receives mock task')
        record['plan'] = {k: plan[k] for k in ('plan_id', 'plan_version_id', 'content_hash')}
        key = [plan['plan_version_id'], review['review_id'], plan['content_hash'], selected_option]
        dispatched = self._dispatch(record, event, 'estimator', key,
                       {'task': 'estimate_handoff', **record['plan'], 'project_revision': p['revision'],
                        'plan_review_id': review['review_id'], 'selected_option_id': selected_option,
                        'snapshot_id': s['snapshot_id'], 'b29_result_ref': transition['result_ref'],
                        'b29_request_id': transition['request_id'], 'source_refs': s['source_refs']})
        if dispatched != 'done':
            self._wait(record, event, 'waiting_estimator', 'TASK_ACCEPTED_NOT_COMPLETED', 'receive validated Estimator outcome')
            return
        # Only a confirmed completed dispatch can establish the immutable checkpoint.
        record['completed_handoff'] = {**record['plan'], 'plan_review_id': review['review_id'],
                                       'selected_option_id': selected_option, 'input_fingerprint': fingerprint(s),
                                       'snapshot_id': s['snapshot_id'], 'project_revision': p['revision'],
                                       'b29_result_ref': transition['result_ref'],
                                       'b29_request_id': transition['request_id']}
        self.store.put(record)
