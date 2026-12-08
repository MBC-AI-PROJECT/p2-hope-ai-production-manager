"""Read-only analysis of recorded API responses; never calls an API."""
import csv
import html
import json
import statistics
from collections import Counter
from .core import ROOT, LABELS, file_hash, write_json
from .compare import load_experiment, export_comparison


def main():
    run,rows,bert,eh,binding=load_experiment('head-seed42')
    result=export_comparison(run,rows,bert,eh,binding)
    source=run/'comparison'; target=run/'comparison-handover';target.mkdir(exist_ok=True)
    records=[json.loads((source/f'{r["sample_id"]}.json').read_text(encoding='utf-8')) for r in rows]
    usage=Counter(); models=Counter()
    for record in records:
        u=record['response']['usage']
        usage['input_tokens']+=u['input_tokens'];usage['output_tokens']+=u['output_tokens']
        usage['cached_input_tokens']+=u.get('input_tokens_details',{}).get('cached_tokens',0)
        usage['reasoning_tokens']+=u.get('output_tokens_details',{}).get('reasoning_tokens',0)
        models[record['actual_response_model']]+=1
    cost=((usage['input_tokens']-usage['cached_input_tokens'])*2+usage['cached_input_tokens']*.1+usage['output_tokens']*10)/1e6
    times=[r['elapsed_ms'] for r in records]
    import numpy as np
    bm=json.loads((run/'final-test/metrics.json').read_text())
    reports={'bert_only':bm,**result['results']}
    agreement=sum(r['bert_prediction']==r['llm_prediction'] for r in result['rows'])
    table=[]
    for method,m in reports.items():
        for language,g in [('all',m),*m['by_language'].items()]:
            table.append(dict(method=method,language=language,accuracy=g['accuracy'],precision_macro=g['precision_macro'],recall_macro=g['recall_macro'],macro_f1=g['macro_f1'],conditional_to_explicit=g['conditional_to_explicit']['count']))
    details=[]
    for r,d,b in zip(rows,result['rows'],bert,strict=True):
        details.append(dict(d,text=r['text'],bert_confidence=float(b['confidence']),bert_selective_status='AUTO' if b['accepted']=='True' else 'REVIEW_REQUIRED',agreement=d['bert_prediction']==d['llm_prediction'],bert_error=d['bert_prediction']!=r['label'],llm_error=d['llm_prediction']!=r['label'],hybrid_error=d['hybrid_prediction']!=r['label']))
    dashboard=dict(status='MEASURED_LLM_AND_CACHED_HYBRID',experiment_sha256=eh,
        requested_model='gpt-6.2-sol',response_models=dict(models),communication_prior_live_model='gpt-6.1-terra',
        successful_api_responses=60,network_denied_prior_attempts=1,total_local_attempts=61,
        usage=dict(usage),usage_priced_usd=cost,uncached_upper_price_usd=result['usage_cost_usd_at_uncached_rate'],
        pricing_note='Usage times official standard rates incl cached discount; not provider invoice. Prior sandbox failure billing not independently confirmed; reservation retained.',
        approved_budget_usd=1.25,conservative_total_reservation_usd=1.07727+.017926,
        llm_latency_ms=dict(mean=statistics.mean(times),p50=float(np.percentile(times,50)),p95=float(np.percentile(times,95)),sum_requests=sum(times),scope='HTTP request wall time including network; sequential; not total workflow elapsed'),
        agreement=dict(count=agreement,total=60,rate=agreement/60),
        routing=dict(policy='pre-test fixed: BERT confidence >=0.50 else reuse LLM',threshold=.5,bert_count=17,llm_count=43,
            bert_selective_coverage=17/60,bert_review_rate=43/60,bert_selective_accuracy=1.,
            llm_auto_coverage=1.,hybrid_auto_coverage=1.,hybrid_review_rate=0.,
            note='Hybrid has no disagreement REVIEW_REQUIRED gate. Valid LLM fallback returns all labels. Not a safety guarantee.'),
        conditional_simulation=dict(calls=43,incremental_reuse_calls=0,cost_usd_at_uncached_rate=result['standalone_hybrid_equivalent_cost_usd'],
            mean_component_sum_ms=statistics.mean(d['hybrid_component_sum_ms'] for d in details),
            status='SIMULATED_COMPONENT_SUM_NOT_LIVE_CONDITIONAL_BENCHMARK'),
        results=reports,summary=table,predictions=details)
    write_json(target/'dashboard.json',dashboard)
    for name,data in [('summary',table),('predictions',details)]:
        with (target/f'{name}.csv').open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
    class_rows=[]
    for method,m in reports.items():
        for label,v in m['per_class'].items(): class_rows.append(dict(method=method,label=label,**v))
        with (target/f'{method}-confusion.csv').open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f);w.writerow(['truth',*LABELS]);w.writerows([label,*v] for label,v in zip(LABELS,m['confusion_matrix']))
    with (target/'per-class.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(class_rows[0]));w.writeheader();w.writerows(class_rows)
    body='<h1>LLM / BERT / Hybrid — measured comparison</h1><p>Test n=60, fixed threshold 0.50. LLM: GPT-6.2 Sol; prior Communication live model: GPT-6.1 Terra. Synthetic data only.</p>'
    body+=f'<p>LLM responses: 60. Usage-priced cost: ${cost:.6f} (not invoice). LLM mean request latency: {statistics.mean(times):.2f} ms. Agreement: {agreement}/60.</p>'
    body+='<p>Hybrid reuses responses: no extra API calls. Conditional 43-call cost/latency are simulations, not live measurements. BERT selective: 17/60 auto, 43 REVIEW_REQUIRED; Hybrid fallback returns all 60 labels.</p>'
    body+='<h2>Accuracy / Macro-F1</h2>'
    for method,m in reports.items():
        body+=f'<h3>{method}</h3>'
        for metric in ['accuracy','macro_f1']:
            body+=f'<div>{metric}: {m[metric]:.4f}<div style="background:#2864d7;width:{m[metric]*600}px;height:18px"></div></div>'
        body+='<table><caption>Confusion: rows truth, columns prediction</caption><tr><th></th>'+''.join('<th>'+x+'</th>' for x in LABELS)+'</tr>'
        for label,values in zip(LABELS,m['confusion_matrix']): body+='<tr><th>'+label+'</th>'+''.join(f'<td style="background:rgba(40,100,215,{v/12})">{v}</td>' for v in values)+'</tr>'
        body+='</table>'
    body+='<h2>Language metrics</h2><table><tr>'+''.join('<th>'+k+'</th>' for k in table[0])+'</tr>'
    for r in table: body+='<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in r.values())+'</tr>'
    body+='</table><h2>Error analysis</h2>'
    for r in details:
        if r['bert_error'] or r['llm_error'] or r['hybrid_error']:
            body+=f'<p><b>{r["sample_id"]}</b> {html.escape(r["text"])}<br>Truth: {r["truth"]}; BERT: {r["bert_prediction"]}; LLM: {r["llm_prediction"]}; Hybrid: {r["hybrid_prediction"]}</p>'
    (target/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>Comparative experiment</title><style>body{font:15px system-ui;margin:30px;max-width:1200px}td,th{border:1px solid #ddd;padding:8px}table{border-collapse:collapse;margin:20px 0}</style>'+body,encoding='utf-8')
    previous=json.loads((ROOT/'docs/bert/evidence/training-final-verification.json').read_text())
    assert all(file_hash(ROOT/k)==v['sha256'] for k,v in previous['artifacts'].items())
    write_json(target/'integrity.json',dict(status='PASS',bert_artifacts_unchanged=True,files={p.name:file_hash(p) for p in target.iterdir() if p.is_file() and p.name!='integrity.json'}))
    print(json.dumps({k:v for k,v in dashboard.items() if k not in ['results','predictions']},ensure_ascii=True,indent=2))


if __name__=='__main__': main()
