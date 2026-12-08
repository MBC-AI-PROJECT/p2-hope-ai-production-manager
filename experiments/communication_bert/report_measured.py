"""Create static SVG charts and supplementary metrics from sealed results only."""
import csv
import html
import json
from sklearn.metrics import precision_recall_fscore_support
from .core import ROOT, LABELS, write_json
from .pipeline import output_path, require_completed_run, require_completed_evaluation


def svg(path, body, width=1000, height=520):
    path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><rect width="100%" height="100%" fill="white"/><g font-family="Arial,sans-serif" font-size="14" fill="#172b4d">{body}</g></svg>', encoding='utf-8')


def main():
    run=output_path('head-seed42')
    require_completed_run(run); require_completed_evaluation(run)
    m=json.loads((run/'final-test/metrics.json').read_text())
    manifest=json.loads((run/'manifest.json').read_text())
    history=json.loads((run/'history.json').read_text())
    rows=list(csv.DictReader((run/'final-test/error-analysis.csv').open(encoding='utf-8-sig',newline='')))
    assert len(rows)==60
    truth=[r['truth'] for r in rows]; pred=[r['prediction'] for r in rows]
    extra={}
    for average in ['macro','micro','weighted']:
        p,r,f,_=precision_recall_fscore_support(truth,pred,labels=LABELS,average=average,zero_division=0)
        extra[average]=dict(precision=float(p),recall=float(r),f1=float(f))
    assert abs(extra['macro']['f1']-m['macro_f1'])<1e-12
    target=run/'dashboard'
    write_json(target/'supplementary-metrics.json',dict(averages=extra,
        errors=sum(a!=b for a,b in zip(truth,pred)),
        explicit_to_conditional=sum(a=='explicit_acceptance' and b=='conditional_acceptance' for a,b in zip(truth,pred)),
        training_peak_allocated_bytes=max(h['peak_cuda_allocated_bytes'] for h in history),
        training_peak_reserved_bytes=max(h['peak_cuda_reserved_bytes'] for h in history),
        source='sealed final-test predictions; no model inference or tuning'))
    body='<text x="25" y="30" font-size="22">Held-out Test confusion matrix (n=60)</text>'
    for j,label in enumerate(LABELS):
        body+=f'<text x="{280+j*110}" y="65" font-size="11">{html.escape(label[:14])}</text>'
    for i,(label,values) in enumerate(zip(LABELS,m['confusion_matrix'])):
        y=90+i*62
        body+=f'<text x="15" y="{y+35}">{label}</text>'
        for j,value in enumerate(values):
            x=270+j*110; light=97-value*5
            body+=f'<rect x="{x}" y="{y}" width="105" height="58" fill="hsl(210,65%,{light}%)"/><text x="{x+48}" y="{y+35}">{value}</text>'
    body+='<text x="25" y="500">Rows: true label | Columns: predicted label | Counts, not percentages</text>'
    svg(target/'confusion_matrix.svg',body)
    groups=[('All',m),('Korean',m['by_language']['ko']),('English',m['by_language']['en'])]
    body='<text x="25" y="30" font-size="22">Test performance by language</text>'
    for i,(name,g) in enumerate(groups):
        y=90+i*120
        body+=f'<text x="25" y="{y+25}">{name}</text>'
        for offset,key,color in [(0,'accuracy','#2764d7'),(40,'macro_f1','#16856a')]:
            value=g[key]
            body+=f'<rect x="150" y="{y+offset}" width="{value*650}" height="30" fill="{color}"/><text x="{160+value*650}" y="{y+offset+22}">{key}: {value:.4f}</text>'
    body+='<text x="25" y="495">Blue: accuracy | Green: macro-F1 | Scale 0–1 | ko/en each n=30</text>'
    svg(target/'language_performance.svg',body)
    body='<text x="25" y="30" font-size="22">Validation macro-F1 by epoch (Test excluded)</text>'
    points=[]
    for h in history:
        x=60+(h['epoch']-1)*92; y=430-h['validation']['macro_f1']*350
        points.append(f'{x},{y}')
        body+=f'<circle cx="{x}" cy="{y}" r="5" fill="#2764d7"/><text x="{x-10}" y="470">{h["epoch"]}</text><text x="{x-18}" y="{y-12}">{h["validation"]["macro_f1"]:.3f}</text>'
    body+=f'<polyline points="{" ".join(points)}" fill="none" stroke="#2764d7" stroke-width="2"/><text x="25" y="505">Best epoch: {manifest["best_epoch"]} | Validation-only selection | y-axis 0–1</text>'
    svg(target/'validation_curve.svg',body)
    with (target/'training_history.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['epoch','training_loss','validation_macro_f1','peak_cuda_allocated_bytes'])
        w.writerows([h['epoch'],h['training_loss'],h['validation']['macro_f1'],h['peak_cuda_allocated_bytes']] for h in history)
    (target/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>Measured BERT experiment</title><h1>Measured BERT Only — head-seed42</h1><p>Synthetic test n=60. Accuracy 60%; macro-F1 0.5606. Not production readiness evidence.</p>'+''.join(f'<p><img src="{name}.svg" alt="{name}" style="max-width:100%"></p>' for name in ['confusion_matrix','language_performance','validation_curve']),encoding='utf-8')
    print(json.dumps(extra))


if __name__=='__main__':
    main()
