"""LLM Only and cached Hybrid comparison. No network by default."""
import argparse
import csv
import hashlib
import json
import math
import os
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path
from .core import ROOT,LABELS,file_hash,write_json,validate_input
from .pipeline import prepared_inputs,output_path,require_completed_run,require_completed_evaluation,assert_provenance,validate_selection

HERE=ROOT/'experiments/communication_bert'


def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False).encode()).hexdigest()


def configuration():
    return json.loads((HERE/'comparison_config.json').read_text(encoding='utf-8'))


def require_paid_approval(approval,experiment_hash):
    if (not isinstance(approval,dict) or approval.get('approved') is not True or approval.get('approved_by')!='김형석'
        or approval.get('experiment_sha256')!=experiment_hash or approval.get('max_calls')!=60
        or not isinstance(approval.get('max_usd'),(float,int)) or isinstance(approval.get('max_usd'),bool)
        or not math.isfinite(approval['max_usd']) or approval['max_usd']<=0):
        raise ValueError('PAID_APPROVAL_REQUIRED: explicit human approval bound to this experiment is missing')
    try:
        stamp=datetime.fromisoformat(approval.get('approved_at',''))
        if stamp.tzinfo is None: raise ValueError('timezone required')
    except (ValueError,TypeError) as exc:
        raise ValueError('PAID_APPROVAL_REQUIRED: actual approval time with timezone required') from exc

def route_hybrid(bert_prediction,accepted,llm_prediction):
    if bert_prediction not in LABELS or type(accepted) is not bool:
        raise ValueError('invalid BERT prediction/accepted flag')
    if accepted: return bert_prediction
    if llm_prediction not in LABELS: raise ValueError('missing/invalid LLM fallback')
    return llm_prediction

def parse_response(response):
    if response.get('status')!='completed':
        raise ValueError('LLM_INCOMPLETE: no prediction scored')
    texts=[]
    for item in response.get('output',[]):
        for content in item.get('content',[]):
            if content.get('type')=='refusal': raise ValueError('LLM_REFUSAL: no prediction scored')
            if content.get('type')=='output_text': texts.append(content.get('text',''))
    try: value=json.loads(''.join(texts))
    except (ValueError,TypeError) as exc: raise ValueError('LLM_BAD_JSON') from exc
    if not isinstance(value,dict) or set(value)!={'label'} or value['label'] not in LABELS:
        raise ValueError('LLM_BAD_LABEL')
    return value['label']


def payload_for(row,config,prompt=None):
    text=validate_input(row['text'],row['scope'])
    return dict(model=config['model'],instructions=prompt if prompt is not None else (HERE/'comparison_prompt.txt').read_text(encoding='utf-8'),
        input=json.dumps({'scope':row['scope'],'customer_text':text},ensure_ascii=False),
        reasoning={'effort':config['reasoning_effort']},max_output_tokens=config['max_output_tokens'],store=False,
        service_tier='default',text={'format':{'type':'json_schema','name':'customer_intent','strict':True,
        'schema':{'type':'object','properties':{'label':{'type':'string','enum':list(LABELS)}},'required':['label'],'additionalProperties':False}}})


def estimate_cost(calls,input_tokens,output_tokens,config=None):
    c=config or configuration()
    if any(type(x) is not int or x<0 for x in [calls,input_tokens,output_tokens]): raise ValueError('invalid token/call estimate')
    return calls*(input_tokens*c['input_usd_per_million']+output_tokens*c['output_usd_per_million'])/1_000_000


def planning_report():
    c=configuration()
    per=estimate_cost(1,c['planned_input_tokens'],c['planned_output_tokens_including_reasoning'],c)
    return dict(status='ESTIMATE_NOT_SPEND',config=c,actual_api_calls=0,
        llm_only_calls=60,llm_only_estimated_usd=per*60,
        paired_llm_plus_hybrid_calls=60,paired_estimated_usd=per*60,
        standalone_hybrid_calls_range=[0,60],standalone_hybrid_estimated_usd_range=[0,per*60],
        separate_uncached_both_calls_range=[60,120],separate_uncached_both_estimated_usd_range=[per*60,per*120],
        assumptions='800 input and 256 billed output tokens including reasoning per call; no retries, cache discount, taxes or FX. Actual usage/availability not tested.')


def load_experiment(run_name):
    rows,config,prov=prepared_inputs()
    run=output_path(run_name);require_completed_run(run);require_completed_evaluation(run)
    manifest=json.loads((run/'manifest.json').read_text(encoding='utf-8'));assert_provenance(manifest)
    frozen_path=ROOT/'outputs/bert/dataset-manifests'/f'{run_name}.json'
    frozen=json.loads(frozen_path.read_text(encoding='utf-8'))
    if manifest.get('dataset_manifest_sha256')!=file_hash(frozen_path) or frozen.get('effective_rows')!=rows:
        raise ValueError('frozen dataset mismatch')
    if (frozen['comparison_config_sha256']!=file_hash(HERE/'comparison_config.json') or
        frozen['comparison_prompt_sha256']!=file_hash(HERE/'comparison_prompt.txt')):
        raise ValueError('COMPARISON_CHANGED: prompt/config must be fixed before final test')
    threshold=validate_selection(manifest['threshold_selection'])
    final=run/'final-test'
    if not (final/'metrics.json').is_file(): raise ValueError('BERT_FINAL_TEST_REQUIRED')
    opened=json.loads((final/'opened.json').read_text(encoding='utf-8'))
    if opened['manifest_sha256']!=file_hash(run/'manifest.json'): raise ValueError('final-test manifest mismatch')
    with (final/'error-analysis.csv').open(encoding='utf-8-sig',newline='') as f: bert=list(csv.DictReader(f))
    tests=[r for r in rows if r['split']=='test']
    if len(bert)!=60 or [r['sample_id'] for r in bert]!=[r['sample_id'] for r in tests]:
        raise ValueError('BERT prediction coverage/order mismatch')
    for row,pred in zip(tests,bert,strict=True):
        confidence=float(pred['confidence'])
        expected_accepted=threshold is not None and confidence>=threshold
        if (pred['text']!=row['text'] or pred['truth']!=row['label'] or pred['language']!=row['language']
            or pred['prediction'] not in LABELS or not math.isfinite(confidence) or not 0<=confidence<=1
            or pred['accepted']!=str(expected_accepted)):
            raise ValueError('BERT prediction/provenance mismatch')
    binding=dict(dataset_manifest_sha256=file_hash(frozen_path),bert_manifest_sha256=file_hash(run/'manifest.json'),
        bert_predictions_sha256=file_hash(final/'error-analysis.csv'),comparison_config_sha256=frozen['comparison_config_sha256'],
        comparison_prompt_sha256=frozen['comparison_prompt_sha256'])
    return run,tests,bert,digest(binding),binding


def load_request_snapshot(binding,config_path=None,prompt_path=None):
    config_bytes=(config_path or HERE/'comparison_config.json').read_bytes()
    prompt_bytes=(prompt_path or HERE/'comparison_prompt.txt').read_bytes()
    if (hashlib.sha256(config_bytes).hexdigest()!=binding.get('comparison_config_sha256') or
        hashlib.sha256(prompt_bytes).hexdigest()!=binding.get('comparison_prompt_sha256')):
        raise ValueError('COMPARISON_CHANGED: request bytes differ from approved binding')
    return json.loads(config_bytes),prompt_bytes.decode('utf-8')


def reserve_paid_execution(target,experiment_hash):
    target.mkdir(parents=True,exist_ok=True)
    try:
        with (target/'paid-execution-lock.json').open('x',encoding='utf-8') as f:
            json.dump({'experiment_sha256':experiment_hash,'policy':'persistent; no concurrent execution or automatic retry'},f)
    except FileExistsError as exc:
        raise ValueError('PAID_EXECUTION_ALREADY_RESERVED: use cached replay; inspect incomplete attempts manually') from exc


def execute_live(run,rows,experiment_hash,binding,approval):
    require_paid_approval(approval,experiment_hash)
    c,prompt=load_request_snapshot(binding)
    if c['endpoint']!='https://api.openai.com/v1/responses' or c['max_calls']!=60 or c['automatic_retries']!=0:
        raise ValueError('unsupported paid execution configuration')
    key=os.environ.get('OPENAI_API_KEY')
    if not key: raise ValueError('OPENAI_API_KEY is not set; never write it to a file')
    target=run/'comparison'
    plan_path=target/'experiment.json'
    plan=dict(experiment_sha256=experiment_hash,binding=binding)
    # Conservative byte-based input allowance plus framing; not a provider hard spending limit.
    bodies={r['sample_id']:payload_for(r,c,prompt) for r in rows}
    bounds={sid:estimate_cost(1,len(json.dumps(body,ensure_ascii=False).encode())+2048,c['max_output_tokens'],c) for sid,body in bodies.items()}
    if sum(bounds.values())>approval['max_usd']:
        raise ValueError('BUDGET_TOO_SMALL: conservative planned reservation exceeds approval')
    reserve_paid_execution(target,experiment_hash)
    if plan_path.exists() and json.loads(plan_path.read_text())!=plan: raise ValueError('comparison binding changed')
    write_json(plan_path,plan)
    ledger=target/'calls.jsonl'
    events=[json.loads(x) for x in ledger.read_text(encoding='utf-8').splitlines()] if ledger.exists() else []
    reserves={e['sample_id']:e for e in events if e['event']=='reserved'}
    for row in rows:
        sid=row['sample_id'];body=bodies[sid];cache=target/f'{sid}.json'
        if cache.exists():
            old=json.loads(cache.read_text(encoding='utf-8'))
            if old.get('experiment_sha256')!=experiment_hash or old.get('request_sha256')!=digest(body):
                raise ValueError('stale LLM cache')
            parse_response(old['response']);continue
        if sid in reserves: raise ValueError('UNRESOLVED_API_ATTEMPT: inspect prior attempt; no automatic retry')
        if len(reserves)>=approval['max_calls']: raise ValueError('CALL_LIMIT_REACHED')
        reservation=dict(event='reserved',sample_id=sid,experiment_sha256=experiment_hash,reserved_usd_estimate=bounds[sid])
        with ledger.open('a',encoding='utf-8') as f: f.write(json.dumps(reservation)+'\n');f.flush()
        reserves[sid]=reservation
        request=urllib.request.Request(c['endpoint'],data=json.dumps(body,ensure_ascii=False).encode(),
            headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'},method='POST')
        start=time.perf_counter()
        try:
            with urllib.request.urlopen(request,timeout=120) as response: raw=json.load(response)
        except Exception as exc:
            # Unknown charge on timeout: retain reservation and never retry silently.
            write_json(target/f'{sid}.failure.json',dict(status='UNRESOLVED',error_type=type(exc).__name__,retry=False))
            raise RuntimeError(f'API attempt failed for {sid}; no automatic retry') from None
        record=dict(experiment_sha256=experiment_hash,request_sha256=digest(body),response=raw,
            actual_response_model=raw.get('model'),elapsed_ms=(time.perf_counter()-start)*1000)
        write_json(cache,record) # preserve incomplete/refused response and usage too
        parse_response(raw)
    return target


def export_comparison(run,rows,bert,experiment_hash,binding):
    import numpy as np
    from .metrics import summarize
    c,prompt=load_request_snapshot(binding)
    target=run/'comparison';llm=[];hybrid=[];details=[];calls_cost=0.;hybrid_cost=0.
    bmetrics=json.loads((run/'final-test/metrics.json').read_text(encoding='utf-8'))
    btimes=bmetrics['latency']['per_sample_ms']
    for i,(row,bpred) in enumerate(zip(rows,bert,strict=True)):
        path=target/f'{row["sample_id"]}.json'
        if not path.is_file(): raise ValueError('LLM_CACHE_INCOMPLETE: no synthetic replacement')
        record=json.loads(path.read_text(encoding='utf-8'))
        if record['experiment_sha256']!=experiment_hash or record['request_sha256']!=digest(payload_for(row,c,prompt)):
            raise ValueError('LLM cache provenance mismatch')
        label=parse_response(record['response']);accepted=bpred['accepted']=='True'
        chosen=route_hybrid(bpred['prediction'],accepted,label)
        usage=record['response'].get('usage',{})
        if not all(type(usage.get(k)) is int and usage[k]>=0 for k in ['input_tokens','output_tokens']):
            raise ValueError('usage missing; cost cannot be measured')
        cost=estimate_cost(1,usage['input_tokens'],usage['output_tokens'],c)
        calls_cost+=cost;hybrid_cost+=0 if accepted else cost
        llm.append(LABELS.index(label));hybrid.append(LABELS.index(chosen))
        details.append(dict(sample_id=row['sample_id'],language=row['language'],truth=row['label'],bert_prediction=bpred['prediction'],
            llm_prediction=label,hybrid_prediction=chosen,hybrid_route='bert' if accepted else 'llm',
            llm_request_ms=record['elapsed_ms'],hybrid_component_sum_ms=btimes[i]+(0 if accepted else record['elapsed_ms']),
            usage_cost_usd_at_uncached_rate=cost,conditional_to_explicit= row['label']=='conditional_acceptance' and chosen=='explicit_acceptance'))
    truth=[LABELS.index(r['label']) for r in rows]
    reports={}
    for name,predictions in [('llm_only',llm),('hybrid_cached_routing',hybrid)]:
        p=np.eye(6)[predictions] # hard labels only, not calibrated model probabilities
        m=summarize(truth,p,0.0)
        m['confidence_note']='one-hot encoding of hard labels for metrics only; not confidence estimates'
        m['by_language']={lang:summarize([truth[i] for i,r in enumerate(rows) if r['language']==lang],p[[i for i,r in enumerate(rows) if r['language']==lang]],0.) for lang in ['ko','en']}
        reports[name]=m
    fallback=sum(x['hybrid_route']=='llm' for x in details)
    result=dict(status='MEASURED_API_WITH_CACHED_HYBRID_ROUTING',experiment_sha256=experiment_hash,results=reports,
        actual_api_requests=60,usage_cost_usd_at_uncached_rate=calls_cost,standalone_hybrid_equivalent_calls=fallback,
        standalone_hybrid_equivalent_cost_usd=hybrid_cost,incremental_hybrid_api_requests=0,
        latency_note='LLM request time measured; Hybrid latency is sum of separately observed BERT/LLM components, not a live sequential benchmark',
        pricing_note='usage-based estimate at uncached standard rates, not provider invoice; excludes tax/FX/cache discounts',rows=details)
    write_json(target/'comparison-dashboard.json',result)
    with (target/'comparison-predictions.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(details[0]));w.writeheader();w.writerows(details)
    with (target/'comparison-summary.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['method','language','accuracy','precision_macro','recall_macro','macro_f1','conditional_to_explicit_count'])
        for name,m in [('bert_only',bmetrics),*reports.items()]:
            for lang,g in [('all',m),*m['by_language'].items()]:
                w.writerow([name,lang,*[g[k] for k in ['accuracy','precision_macro','recall_macro','macro_f1']],g['conditional_to_explicit']['count']])
    return result


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run-name',default='head-seed42');p.add_argument('--plan',action='store_true')
    p.add_argument('--execute-paid',action='store_true');p.add_argument('--approval-file')
    p.add_argument('--replay-cached',action='store_true')
    a=p.parse_args(argv)
    if a.plan:
        report=planning_report();write_json(ROOT/'docs/bert/evidence/comparison-cost-plan.json',report)
        print(json.dumps(report,ensure_ascii=False,indent=2));return
    if not a.execute_paid and not a.replay_cached:
        raise ValueError('PAID_EXECUTION_DISABLED: use --plan; actual API requires separate approval')
    if a.execute_paid and a.replay_cached: raise ValueError('choose paid execution OR offline replay')
    run,rows,bert,exp_hash,binding=load_experiment(a.run_name)
    if a.execute_paid:
        if not a.approval_file: raise ValueError(f'PAID_APPROVAL_REQUIRED: experiment_sha256={exp_hash}')
        ap=Path(a.approval_file).resolve()
        if not ap.is_relative_to(ROOT): raise ValueError('approval file must be in this worktree')
        approval=json.loads(ap.read_text(encoding='utf-8-sig'))
        execute_live(run,rows,exp_hash,binding,approval)
    export_comparison(run,rows,bert,exp_hash,binding)
    print('Comparison exported; Hybrid uses recorded LLM responses, not extra API calls')


if __name__=='__main__':
    try: main()
    except (ValueError,RuntimeError) as exc: print(str(exc),file=sys.stderr);sys.exit(2)
