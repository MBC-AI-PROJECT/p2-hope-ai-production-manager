"""Six repeatable MOCK / SYNTHETIC scenarios; no reviews are minted at runtime."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from .contracts import ROOT, load_json, validate_response
from .mock_backend import MockBackend, MOCK_TOKEN
from .workflow import Estimator


def load_fixture(name):
    return load_json(ROOT / 'fixtures' / (name + '.json'))


def run_demo():
    rows = []
    for name, fixture_name, expected in [
        ('INITIAL_ESTIMATE', 'initial', 'MOCK_DRAFT_READY'),
        ('OFFICIAL_B15_REGRESSION', None, 'MOCK_DRAFT_READY'),
        ('REVISED_ESTIMATE', 'revised', 'MOCK_DRAFT_READY'),
        ('PLAN_REVIEW_REQUIRED', 'revised', 'REVIEW_REQUIRED'),
        ('EQUIPMENT_CLARIFICATION', 'unknown-equipment', 'REVIEW_REQUIRED'),
        ('STALE_VERSION', 'revised', 'REVIEW_REQUIRED'),
    ]:
        backend = MockBackend()
        context = load_fixture(fixture_name) if fixture_name else None
        if name == 'PLAN_REVIEW_REQUIRED':
            context['review'] = load_fixture('initial')['review']
        if name == 'STALE_VERSION':
            backend.failure = 'STALE_VERSION'
        before = deepcopy(context['previous_estimate']) if context else None
        if context:
            result = Estimator(backend).run(context, idempotency_key='mock-demo-' + name)
        else:
            ex = backend.examples['B15']
            status, response = backend.write('B15', 'DOC-EST-EXAMPLE-1', ex['request'],
                                             token=MOCK_TOKEN, idempotency_key='mock-contract-b15')
            validate_response(response)
            result = dict(mode='MOCK / SYNTHETIC', status='MOCK_DRAFT_READY' if status == 201 else 'REVIEW_REQUIRED',
                          request=deepcopy(ex['request']), response=response,
                          note='계약 단위 회귀 전용. Workflow 검토 Gate 우회 권한이 아님.', can_submit_estimate=False)
        counts = {op: backend.count(op) for op in ('B13','B14','B15','B29','APPROVAL')}
        expected_operation = 'B14' if name == 'INITIAL_ESTIMATE' else 'B15'
        expected_writes = 0 if name in ('PLAN_REVIEW_REQUIRED','EQUIPMENT_CLARIFICATION') else 1
        unchanged = context is None or context['previous_estimate'] == before
        passed = (result['status'] == expected and counts[expected_operation] == expected_writes
                  and counts['B29'] == 0 and counts['APPROVAL'] == 0 and unchanged)
        passed = passed and result['can_submit_estimate'] is False and result['mode'] == 'MOCK / SYNTHETIC'
        if expected == 'MOCK_DRAFT_READY':
            saved = (backend.examples['B14'] if name == 'INITIAL_ESTIMATE' else
                     backend.examples['B15'] if name == 'OFFICIAL_B15_REGRESSION' else backend.derived['revised'])
            passed = (passed and result['request'] == saved['request'] and result['response'] == saved['response']
                      and len(backend.created) == 1 and counts['B14'] + counts['B15'] == 1)
        else:
            expected_reason = {'PLAN_REVIEW_REQUIRED': 'PRODUCTION_PLAN_REVIEW_REQUIRED',
                               'EQUIPMENT_CLARIFICATION': 'EQUIPMENT_REVIEW_REQUIRED',
                               'STALE_VERSION': 'STALE_VERSION'}[name]
            passed = passed and result.get('reason_code') == expected_reason and bool(result.get('reason'))
            if name == 'EQUIPMENT_CLARIFICATION':
                passed = passed and bool(result.get('clarification_questions')) and bool(result.get('missing_item_refs'))
            if name == 'STALE_VERSION':
                passed = passed and result.get('error_envelope') == backend.errors['STALE_VERSION']['response']
        if name in ('PLAN_REVIEW_REQUIRED','EQUIPMENT_CLARIFICATION','STALE_VERSION'):
            passed = passed and counts['B14'] == 0 and len(backend.created) == 0
        rows.append(dict(name=name, mode='MOCK / SYNTHETIC', result=result, call_counts=counts,
                         calls=backend.calls, created_count=len(backend.created),
                         previous_estimate_unchanged=unchanged, verdict='PASS' if passed else 'FAIL'))
    return dict(mode='MOCK / SYNTHETIC', model_execution='NOT_TESTED', live_backend='NOT_TESTED',
                verdict='PASS' if all(r['verdict'] == 'PASS' for r in rows) else 'FAIL', scenarios=rows)


def main():
    parser = argparse.ArgumentParser(description='Estimator V0.1 offline fixture demo')
    parser.add_argument('--output', type=Path, help='New JSON evidence file (existing files are never overwritten)')
    args = parser.parse_args()
    report = run_demo()
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open('x', encoding='utf-8') as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
    for row in report['scenarios']:
        total = (row['result'].get('response') or {}).get('data', {}).get('total_krw')
        print(json.dumps(dict(scenario=row['name'], mode=row['mode'], verdict=row['verdict'],
                              status=row['result']['status'], call_counts=row['call_counts'],
                              total_krw=total, reason=row['result'].get('reason')), ensure_ascii=False))
    return 0 if report['verdict'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
