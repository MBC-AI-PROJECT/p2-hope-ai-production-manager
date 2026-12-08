"""Dataset QA only. Does not train, infer intent, or approve labels."""
import json
from collections import Counter
from .core import DATA,ROOT,read_rows,read_reviews,validate_rows,validate_input,row_hash,file_hash,write_json,FIELDS


def audit():
    rows=read_rows()
    result=validate_rows(rows)
    for split in ('train','validation','test'):
        if read_rows(DATA/f'{split}.jsonl')!=[r for r in rows if r['split']==split]:
            result['errors'].append(f'split_export_mismatch:{split}')
    reviews=read_reviews()
    by_id={r.get('sample_id'):r for r in reviews}
    if len(reviews)!=len(rows) or len(by_id)!=len(rows):
        result['errors'].append('review_coverage_or_duplicate')
    for r in rows:
        v=by_id.get(r['sample_id'],{})
        if v.get('source_sha256')!=row_hash(r) or any(v.get(k)!=r[k] for k in FIELDS):
            result['errors'].append(f'review_source_mismatch:{r["sample_id"]}')
    scope_results=[]
    for case in json.loads((DATA/'scope_cases.json').read_text(encoding='utf-8')):
        try:
            validate_input(case['text'],case['scope']); actual='VALID'
        except ValueError as exc:
            actual=str(exc).split(':')[0]
        scope_results.append(dict(case_id=case['case_id'],expected=case['expected'],actual=actual,passed=actual==case['expected']))
    if not all(r['passed'] for r in scope_results):
        result['errors'].append('scope_cases_failed')
    result.update(scope_cases=scope_results,review_status_counts=dict(Counter(r['review_status'] for r in reviews)),
                  dataset_sha256=file_hash(DATA/'dataset.jsonl'),review_csv_sha256=file_hash(DATA/'label_review.csv'),
                  training_executed=False,final_evaluation_executed=False)
    result['status']='PASS' if not result['errors'] else 'FAIL'
    return result


def main():
    result=audit()
    write_json(DATA/'quality_report.json',result)
    write_json(ROOT/'docs/bert/evidence/dataset-quality.json',result)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if result['errors']:
        raise SystemExit(1)


if __name__=='__main__':
    main()
