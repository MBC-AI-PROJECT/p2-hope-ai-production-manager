"""Preparation CLI. Default only prints approval bindings; no model/Backend call.

Live requires an operator-authored approval file for every selected synthetic case.
No approval files containing approved=true are distributed by this project.
"""
import argparse
import asyncio
from dataclasses import asdict,replace
import json
import uuid
import hashlib
from pathlib import Path
from agent_runtime import canonical_hash
from communication_agent import unique_object
from producer_live_adapter import Approval,Budget,LiveLimits,ProducerModelAdapter,HTTPTransport,MODELS,PRICE_DATE
from producer_live_runtime import ProducerPreparedRuntime
from producer_runtime import HostContext
from producer_runtime_tools import ProducerMockTools
from producer_live_cases import make_case
from producer_live_safety import SafetyGate,experiment_scope,private_root,need,load_private_approval


def binding(case,provider,limits,budget):
    return dict(approved=False,provider=provider,model=MODELS[provider],input_hash=canonical_hash(case['input']),
        limits_hash=canonical_hash(asdict(limits)),experiment_budget_hash=budget.config_hash,price_date=PRICE_DATE,
        expires_at='',operator_reference='')


async def main_async(args):
    profile=getattr(args,'timeout_profile','default')
    need(profile in ('default','request-60-v041'),'TIMEOUT_PROFILE_INVALID')
    seconds=getattr(args,'batch_seconds',240)
    optimized=getattr(args,'runtime_version','0.3')=='0.4'
    if profile=='request-60-v041':
        need(optimized and args.provider=='openai' and args.cases==[1] and seconds==240,
             'TIMEOUT_PROFILE_SCOPE_INVALID')
    limits=LiveLimits()
    if profile=='request-60-v041':limits=replace(limits,request_timeout=60)
    budget=Budget(max_requests=10,max_usd='3.00');cases=[make_case(n) for n in args.cases]
    need(len(cases)<=2 and len({c['case_id'] for c in cases})==len(cases) and 0<seconds<=240,'SAFETY_CONFIG_INVALID')
    scope=experiment_scope(args.provider,MODELS[args.provider],limits,budget,cases,seconds,PRICE_DATE)
    if profile!='default':scope['timeout_profile']=profile
    if optimized:
        need(args.provider=='openai','V04_PROVIDER_NOT_SUPPORTED')
        scope['runtime_version']='0.4'
        for name in ('producer_optimization_v04.py','producer_prompt_v04.txt'):
            scope['source_hashes'][name]=hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
    if args.mode=='prepare':
        return dict(status='PREPARED_NOT_EXECUTED',provider=args.provider,model=MODELS[args.provider],limits=asdict(limits),
                    budget=dict(max_requests=budget.max_requests,max_usd=str(budget.max_usd)),
                    bindings={c['case_id']:binding(c,args.provider,limits,budget) for c in cases},
                    experiment_binding=dict(approved=False,experiment_id=str(uuid.uuid4()),scope_hash=canonical_hash(scope),expires_at='',operator_reference=''),
                    experiment_scope=scope,batch_seconds=seconds,
                    live_generation='NOT_TESTED',account_availability='NOT_VERIFIED')
    if not args.approval_file:return dict(status='FAIL',error='LIVE_NOT_APPROVED',provider_requests=0)
    approvals=load_private_approval(args.approval_file)
    need(set(approvals)=={'experiment','cases'} and approvals['experiment'].get('approved') is True,'LIVE_NOT_APPROVED')
    gate=SafetyGate(private_root(),approvals['experiment'],scope)
    # Validate whole batch before dispatching any request; missing approval never means consent.
    records=[];models=[]
    for c in cases:
        approval=Approval(**approvals['cases'].get(c['case_id'],{}));approval.check(args.provider,c['input'],limits,budget)
        if optimized:
            from producer_optimization_v04 import OptimizedAdapter
            models.append(OptimizedAdapter(case_id=c['case_id'],timeout_profile=profile,provider=args.provider,transport=HTTPTransport(),limits=limits,budget=budget,approval=approval,safety_gate=gate))
        else:models.append(ProducerModelAdapter(provider=args.provider,transport=HTTPTransport(),limits=limits,budget=budget,approval=approval,safety_gate=gate))
    try:
        async with asyncio.timeout(gate.remaining()):
            for c,model in zip(cases,models):
                gate.check()
                runtime=ProducerPreparedRuntime
                if optimized:
                    from producer_optimization_v04 import OptimizedRuntime
                    runtime=OptimizedRuntime
                result=await runtime(model,ProducerMockTools(c['input'],c['backend'])).run(c['input'],HostContext.from_input(c['input']))
                records.append(dict(case_id=c['case_id'],result=result))
                if result['status']!='PASS' or budget.halted:break
                gate.check()
    except Exception as exc:
        # V0.4 preserves batch boundary diagnostics even when gate.check raises
        # after a completed case rather than through asyncio cancellation.
        if not isinstance(exc,TimeoutError) and (not optimized or getattr(exc,'code',None)!='BATCH_TIMEOUT'):raise
        budget.halted=True
        if optimized:
            for c,m in zip(cases,models):
                if c['case_id'] not in {r['case_id'] for r in records}:
                    m.trace.emit('case_skipped' if m.request_count==0 else 'case_end',error_code='BATCH_TIMEOUT')
            records.extend(dict(case_id=c['case_id'],result=dict(status='NOT_EXECUTED' if m.request_count==0 else 'FAIL',error='BATCH_TIMEOUT',
                diagnostics=m.trace.rows,provider_requests=m.request_count,usage=m.usage,reserved_usd=str(m.reserved)))
                for c,m in zip(cases,models) if c['case_id'] not in {r['case_id'] for r in records})
        return dict(status='FAIL',error='BATCH_TIMEOUT',records=records,provider_requests=budget.requests,reserved_usd=str(budget.reserved),human_scores=None)
    if optimized:
        for c,m in zip(cases,models):
            if c['case_id'] not in {r['case_id'] for r in records}:
                m.trace.emit('case_skipped',error_code='PREVIOUS_CASE_FAILED')
                records.append(dict(case_id=c['case_id'],result=dict(status='NOT_EXECUTED',error='PREVIOUS_CASE_FAILED',diagnostics=m.trace.rows)))
    return dict(status='REVIEW_REQUIRED',records=records,provider_requests=budget.requests,reserved_usd=str(budget.reserved),estimated_usd=str(budget.actual),human_scores=None)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--mode',choices=['prepare','live'],default='prepare')
    parser.add_argument('--provider',choices=list(MODELS),default='openai');parser.add_argument('--cases',nargs='+',type=int,default=[1,3]);parser.add_argument('--approval-file')
    parser.add_argument('--batch-seconds',type=float,default=240)
    parser.add_argument('--runtime-version',choices=['0.3','0.4'],default='0.3')
    parser.add_argument('--timeout-profile',choices=['default','request-60-v041'],default='default')
    args=parser.parse_args()
    try:
        result=asyncio.run(main_async(args))
    except Exception as exc:
        from communication_agent import AgentError
        result=dict(status='FAIL',error=exc.code if isinstance(exc,AgentError) else 'PREPARATION_INVALID')
    print(json.dumps(result,ensure_ascii=False))
    return 1 if result['status']=='FAIL' else 0


if __name__=='__main__':raise SystemExit(main())
