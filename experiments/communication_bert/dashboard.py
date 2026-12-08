"""Export measured BERT results for a dashboard without product integration."""
import argparse
import csv
import html
import json
import sys
from .core import LABELS,write_json,file_hash
from .pipeline import output_path,require_completed_run,require_completed_evaluation,assert_provenance


def export_dashboard(run):
    require_completed_run(run)
    require_completed_evaluation(run)
    manifest=json.loads((run/'manifest.json').read_text(encoding='utf-8'))
    assert_provenance(manifest)
    source=run/'final-test/metrics.json'
    if not source.is_file():
        raise ValueError('FINAL_TEST_REQUIRED: no measured metrics; will not fabricate dashboard values')
    metrics=json.loads(source.read_text(encoding='utf-8'))
    if metrics.get('split')!='test' or metrics.get('threshold_tuned_on_test') is not False:
        raise ValueError('invalid final test provenance')
    target=run/'dashboard'
    target.mkdir(exist_ok=True)
    summary=[]
    for language,group in [('all',metrics),*metrics['by_language'].items()]:
        summary.append(dict(method='bert_only',language=language,accuracy=group['accuracy'],precision_macro=group['precision_macro'],
            recall_macro=group['recall_macro'],macro_f1=group['macro_f1'],conditional_to_explicit_count=group['conditional_to_explicit']['count'],
            conditional_to_explicit_rate=group['conditional_to_explicit']['rate'],api_calls=0,api_cost_usd=0))
    with (target/'summary.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(summary[0]));w.writeheader();w.writerows(summary)
    with (target/'confusion_matrix.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['true_label',*LABELS])
        for label,values in zip(LABELS,metrics['confusion_matrix'],strict=True):
            w.writerow([label,*values])
    cells=['<tr><th>정답 / 예측</th>'+''.join('<th>'+x+'</th>' for x in LABELS)+'</tr>']
    for label,values in zip(LABELS,metrics['confusion_matrix'],strict=True):
        cells.append('<tr><th>'+label+'</th>'+''.join('<td>'+str(v)+'</td>' for v in values)+'</tr>')
    (target/'confusion_matrix.html').write_text('<!doctype html><meta charset="utf-8"><title>BERT Test Confusion Matrix</title><style>body{font:14px system-ui}td,th{padding:12px;border:1px solid #ccc}table{border-collapse:collapse}</style><h1>Held-out Test · BERT</h1><table>'+''.join(cells)+'</table>',encoding='utf-8')
    (target/'predictions.csv').write_bytes((run/'final-test/error-analysis.csv').read_bytes())
    write_json(target/'dashboard.json',dict(status='MEASURED',summary=summary,metrics=metrics,source_sha256=file_hash(source),
        training_duration_seconds=manifest['duration_seconds'],manifest_sha256=file_hash(run/'manifest.json')))
    return target


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run-name',default='head-seed42');a=p.parse_args()
    print(export_dashboard(output_path(a.run_name)))


if __name__=='__main__':
    try: main()
    except ValueError as exc: print(str(exc),file=sys.stderr);sys.exit(2)
