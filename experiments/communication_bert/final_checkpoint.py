"""Independent stdlib-only recomputation from stored evidence. No model/network calls."""
import csv
import hashlib
import json
import statistics
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
LABELS=['question','unclear','revision_requested','conditional_acceptance','explicit_acceptance','rejected']


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def calculate(truth,pred):
    cm=[[sum(a==x and b==y for a,b in zip(truth,pred)) for y in LABELS] for x in LABELS]
    scores=[]
    for i in range(6):
        tp=cm[i][i]; actual=sum(cm[i]); predicted=sum(row[i] for row in cm)
        precision=tp/predicted if predicted else 0.; recall=tp/actual if actual else 0.
        scores.append((precision,recall,2*precision*recall/(precision+recall) if precision+recall else 0.))
    return dict(accuracy=sum(a==b for a,b in zip(truth,pred))/len(truth),
        precision_macro=statistics.mean(x[0] for x in scores),recall_macro=statistics.mean(x[1] for x in scores),
        macro_f1=statistics.mean(x[2] for x in scores),confusion_matrix=cm)


def main():
    # Published evidence allows reproduction without weights, GPU, API keys or ignored outputs.
    base=ROOT/'docs/bert/evidence/release/results'
    run=base/'head-seed42'
    if not run.exists():
        run=ROOT/'outputs/bert/head-seed42';base=run.parent
    bert=list(csv.DictReader((run/'final-test/error-analysis.csv').open(encoding='utf-8-sig',newline='')))
    frozen=read_json(base/'dataset-manifests/head-seed42.json')
    tests=[r for r in frozen['effective_rows'] if r['split']=='test']
    assert len(bert)==len(tests)==60
    assert [r['sample_id'] for r in bert]==[r['sample_id'] for r in tests]
    truth=[r['label'] for r in tests]
    assert truth==[r['truth'] for r in bert]
    llm=[];times=[];input_tokens=output_tokens=cached_tokens=0;api_models=set()
    for row in tests:
        rec=read_json(run/'comparison'/f'{row["sample_id"]}.json'); response=rec['response']
        assert response['status']=='completed'
        content=''.join(c['text'] for o in response['output'] for c in o.get('content',[]) if c.get('type')=='output_text')
        label=json.loads(content)['label']; assert label in LABELS;llm.append(label)
        u=response['usage']; input_tokens+=u['input_tokens'];output_tokens+=u['output_tokens'];cached_tokens+=u.get('input_tokens_details',{}).get('cached_tokens',0)
        times.append(rec['elapsed_ms']);api_models.add(response['model'])
    pred=[r['prediction'] for r in bert]
    accepted=[float(r['confidence'])>=.5 for r in bert]
    assert accepted==[r['accepted']=='True' for r in bert]
    hybrid=[b if use else l for b,use,l in zip(pred,accepted,llm)]
    metrics={k:calculate(truth,v) for k,v in [('bert',pred),('llm',llm),('hybrid',hybrid)]}
    bm=read_json(run/'final-test/metrics.json'); comp=read_json(run/'comparison/comparison-dashboard.json')
    for name,stored in [('bert',bm),('llm',comp['results']['llm_only']),('hybrid',comp['results']['hybrid_cached_routing'])]:
        for key,value in metrics[name].items():
            assert value==stored[key] if key=='confusion_matrix' else abs(value-stored[key])<1e-12
    costs=((input_tokens-cached_tokens)*2+cached_tokens*.1+output_tokens*10)/1e6
    assert abs(costs-.044534)<1e-12 and sum(accepted)==17
    assert api_models=={'gpt-6.2-sol'}
    report=dict(status='PASS',method='Independent Python standard-library calculation; no existing metrics/compare implementation imported',
        metrics=metrics,bert_mean_latency_ms=statistics.mean(bm['latency']['per_sample_ms']),llm_mean_latency_ms=statistics.mean(times),
        successful_llm_responses=len(llm),input_tokens=input_tokens,output_tokens=output_tokens,usage_priced_usd=costs,
        hybrid_bert_count=sum(accepted),hybrid_llm_reused_count=60-sum(accepted),conditional_api_reduction_potential=sum(accepted)/60,
        reduction_status='SIMULATED, not measured conditional API calls',bert_retrained=False,paid_api_calls_this_verification=0,
        test_evidence={'prior_full_suite':{'count':52,'log':'docs/bert/evidence/step06-10-tests.txt','scope':'dataset/schema/leakage/review gates, metrics, pipeline, workflow, accelerated and integrity tests before human approval'},
        'later_subset':{'count':15,'log':'docs/bert/evidence/comparison-regression-tests.txt','scope':'test_accelerated + test_accelerated_integrity; overlapping subset of earlier 52, not 15 new independent tests'},'unique_total_claim':'NOT 67'})
    path=ROOT/'docs/bert/evidence/final-independent-verification.json'
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='test_evidence'},indent=2))


if __name__=='__main__':main()
