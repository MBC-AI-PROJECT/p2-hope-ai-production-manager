"""Preparation CLI. Default only prints approval bindings; no model/Backend call.

Live requires an operator-authored approval file for every selected synthetic case.
No approval files containing approved=true are distributed by this project.
"""
import argparse
import asyncio
from dataclasses import asdict
import json
from pathlib import Path
from agent_runtime import canonical_hash
from communication_agent import unique_object
from producer_live_adapter import Approval,Budget,LiveLimits,ProducerModelAdapter,HTTPTransport,MODELS,PRICE_DATE
from producer_live_runtime import ProducerPreparedRuntime
from producer_runtime import HostContext
from producer_runtime_tools import ProducerMockTools
from producer_live_cases import make_case


def binding(case,provider,limits,budget):
    return dict(approved=False,provider=provider,model=MODELS[provider],input_hash=canonical_hash(case['input']),
        limits_hash=canonical_hash(asdict(limits)),experiment_budget_hash=budget.config_hash,price_date=PRICE_DATE,
        expires_at='',operator_reference='')


async def main_async(args):
    limits=LiveLimits();budget=Budget(max_requests=10,max_usd='3.00');cases=[make_case(n) for n in args.cases]
    if args.mode=='prepare':
        return dict(status='PREPARED_NOT_EXECUTED',provider=args.provider,model=MODELS[args.provider],limits=asdict(limits),
                    budget=dict(max_requests=budget.max_requests,max_usd=str(budget.max_usd)),
                    bindings={c['case_id']:binding(c,args.provider,limits,budget) for c in cases},
                    live_generation='NOT_TESTED',account_availability='NOT_VERIFIED')
    if not args.approval_file:return dict(status='FAIL',error='LIVE_NOT_APPROVED',provider_requests=0)
    approvals=json.loads(Path(args.approval_file).read_text(encoding='utf-8'),object_pairs_hook=unique_object)
    # Validate whole batch before dispatching any request; missing approval never means consent.
    records=[];models=[]
    for c in cases:
        approval=Approval(**approvals.get(c['case_id'],{}));approval.check(args.provider,c['input'],limits,budget)
        models.append(ProducerModelAdapter(provider=args.provider,transport=HTTPTransport(),limits=limits,budget=budget,approval=approval))
    for c,model in zip(cases,models):
        result=await ProducerPreparedRuntime(model,ProducerMockTools(c['input'],c['backend'])).run(c['input'],HostContext.from_input(c['input']))
        records.append(dict(case_id=c['case_id'],result=result))
        if result['status']!='PASS' or budget.halted:break
    return dict(status='REVIEW_REQUIRED',records=records,provider_requests=budget.requests,reserved_usd=str(budget.reserved),estimated_usd=str(budget.actual),human_scores=None)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--mode',choices=['prepare','live'],default='prepare')
    parser.add_argument('--provider',choices=list(MODELS),default='openai');parser.add_argument('--cases',nargs='+',type=int,default=[1,3]);parser.add_argument('--approval-file')
    args=parser.parse_args()
    try:
        result=asyncio.run(main_async(args))
    except Exception as exc:
        from communication_agent import AgentError
        result=dict(status='FAIL',error=exc.code if isinstance(exc,AgentError) else 'PREPARATION_INVALID')
    print(json.dumps(result,ensure_ascii=False))
    return 1 if result['status']=='FAIL' else 0


if __name__=='__main__':raise SystemExit(main())
