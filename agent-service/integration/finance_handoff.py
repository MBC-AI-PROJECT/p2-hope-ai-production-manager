"""Non-executing Finance handoff plus explicitly separate original Mock Runtime.

Actual approved-estimate data is never injected into a Finance fixture. The
existing Finance input requires mock mode and a contract; internal B20 does not
establish customer acceptance, contract, delivery or payment. No HTTP tools.

For the optional isolated Mock run, a trusted launcher sets
P2_FINANCE_SOURCE_ROOT to the existing finance package directory. No automatic
source discovery, download, copied implementation or successful fallback.
"""
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from agent_runtime import Principal, canonical_hash
from .contracts import IntegrationError, require


_TUPLE = ('project_id', 'document_version_id', 'target_type', 'target_id',
          'target_version', 'content_hash')
_SCENARIOS = {'contract_review': 'draft', 'billing_review': 'draft',
              'draft_invoice': 'draft', 'settlement_review': 'settled'}


def prepare_finance_handoff(approved, principal):
    """Trusted application input, not an HTTP authentication/approval endpoint."""
    try:
        require(isinstance(principal, Principal), 'FINANCE_PRINCIPAL_REQUIRED')
        project, estimate, approval = (approved[k] for k in ('project', 'estimate', 'approval'))
        pid = project['project_id']
        principal.require(pid, 'read')
        principal.require(pid, 'finance_handoff')
        require(approved.get('source') == 'ACTUAL_BACKEND_READER_AFTER_HUMAN_B20'
                and approved.get('human_receipt_matches') is True,
                'FINANCE_HUMAN_RECEIPT_REQUIRED')
        require(approved.get('execution_enabled') is False and approved.get('writes_authorized') is False,
                'FINANCE_WRITES_NOT_SUPPORTED')
        require(project.get('synthetic') is True and type(project['revision']) is int,
                'FINANCE_PROJECT_BINDING_INVALID')
        require(estimate.get('target_type') == 'ESTIMATE'
                and all(estimate.get(k) == approval.get(k) for k in _TUPLE)
                and estimate.get('project_id') == pid, 'FINANCE_APPROVAL_TUPLE_MISMATCH')
        require(all(isinstance(estimate.get(k), str)
                    and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,199}', estimate[k])
                    for k in ('project_id', 'document_version_id', 'target_id')),
                'FINANCE_DOCUMENT_BINDING_INVALID')
        require(type(estimate.get('target_version')) is int and estimate['target_version'] >= 1
                and isinstance(estimate.get('content_hash'), str)
                and len(estimate['content_hash']) == 64
                and all(c in '0123456789abcdef' for c in estimate['content_hash']),
                'FINANCE_DOCUMENT_BINDING_INVALID')
        require(approval.get('approval_status') == 'approved' and approval.get('approval_id')
                and approval.get('validation_id') and approval.get('approved_by')
                and approval.get('decided_by') == approval['approved_by']
                and approval.get('approved_at') and approval.get('decided_at'),
                'FINANCE_INTERNAL_APPROVAL_REQUIRED')
        require(approval['approved_by'] != approval.get('requested_by')
                and approval['approved_by'] != principal.principal_id,
                'FINANCE_SELF_APPROVAL_FORBIDDEN')
        require(estimate.get('currency') == 'KRW'
                and type(estimate.get('total_krw')) is int and estimate['total_krw'] >= 0,
                'FINANCE_ESTIMATE_AMOUNT_INVALID')
        # This adapter's approved scope is pre-contract only. Customer acceptance
        # requires its own provenance contract; a bool cannot authorize billing.
        require(approved.get('customer_acceptance') is False,
                'FINANCE_CUSTOMER_ACCEPTANCE_NOT_ATTESTED')
        require(project.get('contract_id') is None and project.get('contract') is None,
                'FINANCE_CONTRACT_REVIEW_ADAPTER_REQUIRED')
        binding = {k: deepcopy(estimate[k]) for k in _TUPLE}
        binding.update(approval_id=approval['approval_id'], validation_id=approval['validation_id'],
                       total_krw=estimate['total_krw'], currency='KRW',
                       estimate_document_status=estimate.get('status'))
        stages = [
            ('contract', 'contract_review', ['EXPLICIT_CUSTOMER_ACCEPTANCE_REQUIRED', 'CONTRACT_REQUIRED']),
            ('deposit', 'contract_review', ['CONTRACT_REQUIRED', 'CONFIRMED_DEPOSIT_EVIDENCE_REQUIRED']),
            ('delivery', 'billing_review', ['CONTRACT_REQUIRED', 'HUMAN_DELIVERY_ACCEPTANCE_REQUIRED']),
            ('invoice', 'draft_invoice', ['CONTRACT_REQUIRED', 'BILLING_EVIDENCE_REQUIRED', 'FINANCE_LIVE_ADAPTER_NOT_AVAILABLE']),
            ('balance', 'settlement_review', ['CONTRACT_REQUIRED', 'CONFIRMED_PAYMENT_AND_INVOICE_EVIDENCE_REQUIRED']),
        ]
        result = {
            'schema_version': 'integration.finance-handoff.v0.1', 'status': 'CANDIDATE_ONLY',
            'source': approved['source'], 'source_digest': canonical_hash(approved),
            'project_id': pid, 'project_revision': project['revision'],
            'internal_approval_verified': True, 'approved_estimate': binding,
            'customer_acceptance': False, 'contract_id': None,
            'deposit_confirmed': None, 'delivery_accepted': None,
            'invoice_reference': None, 'current_outstanding_krw': None,
            'finance_runtime_input': None, 'ready_for_native_live_runtime': False,
            'execution_enabled': False, 'business_api_calls': 0,
            'stages': [{'stage': stage, 'native_workflow': workflow, 'status': 'BLOCKED',
                        'blockers': reasons} for stage, workflow, reasons in stages],
            'frontend_notice': 'Internal estimate approval only; contract/payment/delivery facts are not established.',
        }
        return result
    except IntegrationError:
        raise
    except (KeyError, TypeError, ValueError):
        raise IntegrationError('FINANCE_HANDOFF_INVALID') from None


_WORKER = r'''
import hashlib, json, os, sys
from pathlib import Path
root=Path(sys.argv[1]).resolve()
payload=json.loads(sys.stdin.read())
counts={'network_attempts':0,'write_attempts':0,'subprocess_attempts':0}
def guard(event,args):
    if event.startswith('socket.'):
        counts['network_attempts']+=1
        raise RuntimeError('FINANCE_MOCK_NETWORK_DENIED')
    if event in ('subprocess.Popen','os.system','os.posix_spawn'):
        counts['subprocess_attempts']+=1
        raise RuntimeError('FINANCE_MOCK_PROCESS_DENIED')
    if event=='open':
        mode=args[1] or ''
        flags=args[2] or 0
        if any(c in str(mode) for c in 'wax+') or flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):
            counts['write_attempts']+=1
            raise RuntimeError('FINANCE_SOURCE_READONLY')
    if event in ('os.remove','os.rename','os.mkdir','os.rmdir','os.link','os.symlink'):
        counts['write_attempts']+=1
        raise RuntimeError('FINANCE_SOURCE_READONLY')
sys.addaudithook(guard)
sys.path.insert(0,str(root.parent))
from finance.synthetic import load_fixture,principal,request
from finance.schema_guard import canonical_hash
from finance.mock_adapter import MockAdapter
from finance.workflow_engine import FinanceRuntime
from finance.permission_gate import Principal
import finance.workflow_engine as native
if Path(native.__file__).resolve()!=root/'workflow_engine.py':
    raise RuntimeError('FINANCE_SOURCE_IMPORT_MISMATCH')
bundle,digest=load_fixture(payload['scenario'])
actor=principal()
if payload['deny_principal']:
    actor=Principal('FINANCE',frozenset(),actor.workflows)
req=request(bundle,payload['workflow'])
adapter=MockAdapter(bundle,digest,actor,fresh_synthetic_session=True)
output=FinanceRuntime(adapter,actor).run(req)
if canonical_hash(bundle)!=digest:
    raise RuntimeError('FINANCE_FIXTURE_CHANGED')
print(json.dumps({'scope':'ORIGINAL_PINNED_SYNTHETIC_FINANCE_RUNTIME',
 'actual_approved_estimate_injected':False,'project_id':req['project_id'],
 'contract_id':req['contract_id'],'workflow':payload['workflow'],
 'fixture_sha256':hashlib.sha256((root/'fixtures'/(payload['scenario']+'.json')).read_bytes()).hexdigest(),
 'native_source_sha256':hashlib.sha256((root/'workflow_engine.py').read_bytes()).hexdigest(),
 'output':output,'mock_call_ledger':adapter.ledger,'audit':counts},ensure_ascii=True))
'''


def run_original_finance_mock(workflow, *, deny_principal=False, source_root=None):
    """Explicit isolated original fixture run. Never a fallback for actual data."""
    require(workflow in _SCENARIOS, 'FINANCE_MOCK_WORKFLOW_NOT_ALLOWED')
    require(type(deny_principal) is bool, 'FINANCE_MOCK_CONFIGURATION_INVALID')
    configured = source_root if source_root is not None else os.environ.get('P2_FINANCE_SOURCE_ROOT')
    require(bool(configured), 'FINANCE_SOURCE_REQUIRED')
    root = Path(configured).resolve()
    required = ('__init__.py', 'workflow_engine.py', 'mock_adapter.py',
                'synthetic.py', 'fixtures/manifest.json', 'references')
    require(root.is_dir() and all((root / name).exists() for name in required),
            'FINANCE_SOURCE_REQUIRED')
    env = {k: v for k, v in os.environ.items()
           if k.upper() in ('SYSTEMROOT', 'WINDIR', 'SYSTEMDRIVE', 'TEMP', 'TMP')}
    request = {'workflow': workflow, 'scenario': _SCENARIOS[workflow],
               'deny_principal': deny_principal}
    try:
        execution = subprocess.run([sys.executable, '-I', '-B', '-c', _WORKER, str(root)],
            input=json.dumps(request), capture_output=True, text=True, encoding='utf-8',
            env=env, cwd=root, timeout=30, check=False)
        require(execution.returncode == 0, 'FINANCE_NATIVE_RUNTIME_UNAVAILABLE')
        require(len(execution.stdout) <= 1_048_576, 'FINANCE_NATIVE_OUTPUT_TOO_LARGE')
        result = json.loads(execution.stdout)
        require(result.get('scope') == 'ORIGINAL_PINNED_SYNTHETIC_FINANCE_RUNTIME'
                and result.get('actual_approved_estimate_injected') is False
                and result.get('workflow') == workflow, 'FINANCE_MOCK_RESULT_INVALID')
        require(all(value == 0 for value in result['audit'].values()), 'FINANCE_MOCK_IO_ATTEMPTED')
        return result
    except IntegrationError:
        raise
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError):
        raise IntegrationError('FINANCE_NATIVE_RUNTIME_UNAVAILABLE') from None
