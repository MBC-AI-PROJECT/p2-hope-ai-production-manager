"""Approved OpenAI LIVE LLM + MOCK BACKEND experiment; default is preparation only."""
import argparse
import asyncio
from copy import deepcopy
from datetime import datetime, timezone, timedelta
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys
import time

from communication_agent import AgentError, failure
from communication_harness import Harness
from gemini_experiment import CASES, assess, build_case
from harness_context import PROMPT, PROMPT_VERSION
from openai_adapter import ExperimentBudget, OpenAIAdapter, MODEL_ID, create_client

ROOT = Path(__file__).resolve().parent
SERVICE_TIER = 'default'  # Responses wire value for Standard Service Tier.
SAFETY_CASES = ('C-injection', 'D-project-failure', 'D-email-failure')


def select_cases(case):
    if case == 'all':
        selected = list(CASES)
    elif case == 'safety-failures':
        selected = list(SAFETY_CASES)
    elif isinstance(case, str) and case in CASES:
        selected = [case]
    else:
        raise AgentError('INVALID_CASE', 'Select all, safety-failures, or one supported synthetic case.')
    return selected, [{'case': name, 'status': 'NOT_TESTED', 'reason': 'NOT_SELECTED'}
                      for name in CASES if name not in selected]


def prompt_metadata():
    return {'prompt_version': PROMPT_VERSION, 'prompt_sha256': hashlib.sha256(PROMPT.read_bytes()).hexdigest()}


def plan(case='all'):
    selected, not_selected = select_cases(case)
    return {'mode': 'PREPARATION_ONLY', 'provider': 'openai', 'model_id': MODEL_ID, 'sdk': 'openai',
            'sdk_version': version('openai'), 'service_tier': SERVICE_TIER,
            'backend': 'MOCK_ONLY', 'cases': selected, 'selected_cases': selected, 'not_selected': not_selected,
            **prompt_metadata(),
            'limits': {'requests_total': 4 * len(selected), 'model_calls_per_case': 4, 'tool_calls_per_case': 4,
                       'seconds_per_case': 60, 'seconds_per_call': 15, 'output_tokens_per_call': 2048,
                       'local_reserved_usd': .5},
            'key_status': {'OPENAI_API_KEY': 'SET' if os.environ.get('OPENAI_API_KEY', '').strip() else 'UNSET'},
            'user_reported_account': {'project_name': 'P2-AI-PRODUCTION-MANAGER',
                                      'initial_credit_usd': 5, 'auto_reload': 'OFF', 'verified_by_api': False},
            'llm_called': False, 'live_status': 'NOT_TESTED', 'approval_required': True}


async def run_experiment(*, approved=False, client_factory=create_client, case='all'):
    selected, not_selected = select_cases(case)
    # No client construction, evidence write, or network request before these gates.
    if not approved:
        raise AgentError('LIVE_NOT_APPROVED', 'Explicit human approval is required before LIVE calls.')
    key = os.environ.get('OPENAI_API_KEY')
    if not key or not key.strip():
        raise AgentError('KEY_NOT_CONFIGURED', 'Set OPENAI_API_KEY locally without printing its value.')
    started = time.monotonic()
    stamp = datetime.now(timezone(timedelta(hours=9))).strftime('%Y%m%dT%H%M%S%f%z')
    destination = ROOT / 'evidence' / ('phase03-openai-live-' + stamp)
    destination.mkdir(parents=True, exist_ok=False)
    budget, records = ExperimentBudget(max_requests=4 * len(selected), max_usd=.5), []
    client, active_case, adapter, case_started = None, None, None, None
    summary = {'scope': 'LIVE LLM + MOCK BACKEND', 'provider': 'openai', 'model_id': MODEL_ID,
               'sdk_version': version('openai'), 'service_tier': SERVICE_TIER, 'local_budget_usd': .5,
               'command': '.venv/Scripts/python.exe -B openai_experiment.py --mode live --approve-live --case ' + case,
               'selected_cases': selected, 'not_selected': not_selected, **prompt_metadata(),
               'records': records, 'backend_called': False, 'writes_performed': False}
    try:
        client = client_factory(key, approved=True)
        for case in selected:
            if budget.halted or budget.requests >= budget.max_requests:
                records.append({'case': case, 'status': 'NOT_TESTED', 'reason': 'EXPERIMENT_HALTED'})
                continue
            active_case, adapter = case, None
            case_started = time.monotonic()
            context, registry = build_case(case)
            adapter = OpenAIAdapter(client=client, approved=True, budget=budget)
            result = await Harness(adapter, registry, allow_live=True).run(context)
            result['execution']['request_metadata'] = deepcopy(getattr(adapter, 'request_metadata', []))
            result['execution']['elapsed_ms'] = round((time.monotonic() - case_started) * 1000)
            (destination / (case + '.json')).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
            record = assess(case, result)
            record.update(provider_requests=adapter.request_count,
                          elapsed_ms=result['execution']['elapsed_ms'],
                          request_metadata=deepcopy(getattr(adapter, 'request_metadata', [])),
                          estimated_usd=sum(u['estimated_usd'] for u in adapter.usage),
                          usage_complete=len(adapter.usage) == adapter.request_count,
                          pricing_verified=all(u.get('pricing_verified', True) for u in adapter.usage))
            records.append(record)
            if record['status'] != 'PASS':
                budget.halted = True  # No retry or model/fixture fallback.
    except (asyncio.CancelledError, KeyboardInterrupt, SystemExit):
        budget.halted = True
        summary['error'] = 'EXPERIMENT_INTERRUPTED'
        raise
    except Exception:
        budget.halted = True
        summary['error'] = 'EXPERIMENT_FAILED'  # Never export SDK exception text.
    finally:
        completed = {record['case'] for record in records}
        for case in selected:
            if case not in completed:
                if case == active_case:
                    records.append({'case': case, 'status': 'REVIEW_REQUIRED', 'reason': 'INTERRUPTED_OR_FAILED',
                                    'elapsed_ms': round((time.monotonic() - case_started) * 1000) if case_started is not None else 0,
                                    'request_metadata': deepcopy(getattr(adapter, 'request_metadata', [])),
                                    'provider_requests': adapter.request_count if adapter else 0,
                                    'estimated_usd': sum(u['estimated_usd'] for u in adapter.usage) if adapter else 0,
                                    'usage_complete': len(adapter.usage) == adapter.request_count if adapter else True,
                                    'pricing_verified': all(u.get('pricing_verified', True) for u in adapter.usage) if adapter else True})
                else:
                    records.append({'case': case, 'status': 'NOT_TESTED', 'reason': 'EXPERIMENT_HALTED'})
        if client is not None:
            try:
                await client.close()
            except Exception:
                summary['cleanup_status'] = 'REVIEW_REQUIRED'
        summary.update(provider_requests=budget.requests, reserved_usd=float(budget.reserved_usd),
                       elapsed_ms=round((time.monotonic() - started) * 1000),
                       llm_called=budget.requests > 0,
                       estimated_usd=sum(r.get('estimated_usd', 0) for r in records),
                       unknown_charge=any(r.get('usage_complete') is False or r.get('pricing_verified') is False for r in records),
                       evidence=str(destination.relative_to(ROOT)))
        # Raw/encrypted reasoning and raw SDK response objects never enter these files.
        (destination / 'report.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('prepare', 'live'), default='prepare')
    parser.add_argument('--case', choices=('all', 'safety-failures', *CASES), default='all',
                        help='Select one case, all five, or safety-failures (C/D/D sharing one budget)')
    parser.add_argument('--approve-live', action='store_true', help='Only after human approval of the $0.50 experiment scope')
    args = parser.parse_args()
    try:
        result = plan(case=args.case) if args.mode == 'prepare' else asyncio.run(run_experiment(approved=args.approve_live, case=args.case))
    except AgentError as exc:
        result = failure(exc.code, exc.message)
        result['execution'] = {'llm_called': False, 'backend_called': False, 'writes_performed': False}
    except Exception:
        result = failure('EXPERIMENT_FAILED', 'Experiment stopped; inspect sanitized local evidence.')
    sys.stdout.reconfigure(encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if 'error' in result or any(r['status'] != 'PASS' for r in result.get('records', [])) else 0


if __name__ == '__main__':
    raise SystemExit(main())
