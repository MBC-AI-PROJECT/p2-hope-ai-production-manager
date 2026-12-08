"""Offline training/evaluation utilities."""
import csv
import hashlib
import json
import math
import random
import re
import time
from pathlib import Path
from .core import ROOT, DATA, LABELS, MODEL_ID, REVISION, read_rows, read_reviews, reviewed_rows, validate_rows, file_hash, validate_input


def validate_config(config):
    fields={'seed','max_length','batch_size','epochs','learning_rate','weight_decay','max_grad_norm','freeze_encoder','selection_metric','device'}
    if not isinstance(config,dict) or set(config)!=fields:
        raise ValueError('invalid config fields')
    for key,lo,hi in [('seed',0,2**32-1),('max_length',1,512),('batch_size',1,64),('epochs',1,100)]:
        if type(config[key]) is not int or not lo<=config[key]<=hi:
            raise ValueError(f'invalid config:{key}')
    for key,lo,hi in [('learning_rate',0,1),('weight_decay',0,1),('max_grad_norm',0,100)]:
        v=config[key]
        if isinstance(v,bool) or not isinstance(v,(float,int)) or not math.isfinite(v) or not lo<=v<=hi or (key!='weight_decay' and v==0):
            raise ValueError(f'invalid config:{key}')
    if config['freeze_encoder'] is not True or config['selection_metric']!='validation_macro_f1' or config['device']!='cuda':
        raise ValueError('only frozen-encoder CUDA training with validation selection is supported')
    return config

def output_path(name):
    if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}',name):
        raise ValueError('run name must be a simple name, not a path')
    return ROOT/'outputs/bert'/name


def approved_data():
    rows=read_rows()
    report=validate_rows(rows)
    if report['errors']:
        raise ValueError(f'DATA_INVALID:{report["errors"]}')
    effective=reviewed_rows(rows,read_reviews())
    validate_effective_labels(effective)
    return effective


def validate_effective_labels(rows):
    # Keep source annotations provisional, but check the human-corrected labels.
    report=validate_rows([dict(r,label_status='provisional') for r in rows])
    if report['errors']:
        raise ValueError(f'REBALANCE_REQUIRED: corrected labels need dataset rebalancing and renewed review; {report["errors"]}')
    return report


def provenance():
    return dict(dataset_sha256=file_hash(DATA/'dataset.jsonl'),review_sha256=file_hash(DATA/'label_review.csv'),
                config_sha256=file_hash(ROOT/'experiments/communication_bert/config.json'),model_id=MODEL_ID,revision=REVISION,
                model_manifest_sha256=file_hash(ROOT/'docs/bert/evidence/model-manifest.json'),labels=list(LABELS))


def prepared_inputs():
    before=provenance()
    rows=approved_data()
    config=validate_config(json.loads((ROOT/'experiments/communication_bert/config.json').read_text()))
    if before!=provenance():
        raise ValueError('INPUT_CHANGED: dataset/review/config changed during preparation')
    return rows,config,before


def validate_selection(selection):
    if not isinstance(selection,dict) or selection.get('selection_split')!='validation':
        raise ValueError('invalid validation threshold provenance')
    value=selection.get('threshold')
    if selection.get('policy')=='abstain_all' and value is None:
        return None
    if (selection.get('policy')!='confidence_threshold' or isinstance(value,bool)
        or not isinstance(value,(float,int)) or not math.isfinite(value) or not 0<=value<=1):
        raise ValueError('invalid threshold policy/value')
    return value


def require_completed_run(run):
    status=run/'run-status.json'
    manifest=run/'manifest.json'
    if not status.is_file() or not manifest.is_file():
        raise ValueError('TRAINING_INCOMPLETE: manifest/completion marker missing')
    value=json.loads(status.read_text(encoding='utf-8'))
    if value.get('status')!='COMPLETE' or value.get('manifest_sha256')!=file_hash(manifest):
        raise ValueError('TRAINING_INCOMPLETE: invalid completion marker')


def require_completed_evaluation(run):
    final=run/'final-test'
    required=[run/'manifest.json',final/'opened.json',final/'completed.json',final/'metrics.json',final/'error-analysis.csv']
    if not all(p.is_file() for p in required):
        raise ValueError('EVALUATION_INCOMPLETE: missing completion/artifact')
    completion=json.loads((final/'completed.json').read_text(encoding='utf-8'))
    opened=json.loads((final/'opened.json').read_text(encoding='utf-8'))
    manifest_hash=file_hash(run/'manifest.json')
    if (completion.get('status')!='COMPLETE' or completion.get('manifest_sha256')!=manifest_hash or
        opened.get('manifest_sha256')!=manifest_hash or completion.get('metrics_sha256')!=file_hash(final/'metrics.json') or
        completion.get('predictions_sha256')!=file_hash(final/'error-analysis.csv')):
        raise ValueError('EVALUATION_INTEGRITY: mismatched run/metrics/predictions')


def test_fingerprint(rows):
    # Same source holdout remains sealed even if labels/review metadata change.
    test=[{k:r[k] for k in ('sample_id','text','scenario_family_id','language')} for r in rows if r['split']=='test']
    if not test:
        raise ValueError('test split missing')
    return hashlib.sha256(json.dumps(sorted(test,key=lambda r:r['sample_id']),ensure_ascii=False,sort_keys=True).encode()).hexdigest()


def assert_test_unopened(rows,seal_root=None):
    root=seal_root or ROOT/'outputs/bert/test-seals'
    if (root/f'{test_fingerprint(rows)}.json').exists():
        raise ValueError('TEST_ALREADY_OPENED: use a genuinely new held-out dataset for further model selection')


def reserve_final_test(rows,run_name,seal_root=None):
    root=seal_root or ROOT/'outputs/bert/test-seals'
    root.mkdir(parents=True,exist_ok=True)
    path=root/f'{test_fingerprint(rows)}.json'
    try:
        with path.open('x',encoding='utf-8') as f:
            json.dump({'run_name':run_name,'test_fingerprint':test_fingerprint(rows)},f)
    except FileExistsError as exc:
        raise ValueError('TEST_ALREADY_OPENED: this held-out split was reserved by another run') from exc
    return path


def setup_seed(seed):
    import numpy as np
    import torch
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed); torch.cuda.manual_seed_all(seed)
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.benchmark=False


def predict(model,tokenizer,rows,max_length,device='cuda',batch_size=8):
    import numpy as np
    import torch
    model.eval()
    probs=[]
    with torch.inference_mode():
        for start in range(0,len(rows),batch_size):
            texts=[validate_input(r['text'],r['scope']) for r in rows[start:start+batch_size]]
            encoded=tokenizer(texts,padding=True,truncation=True,max_length=max_length,return_tensors='pt').to(device)
            output=model(**encoded).logits
            if not torch.isfinite(output).all():
                raise RuntimeError('nonfinite logits')
            probs.extend(output.softmax(-1).cpu().tolist())
    return np.asarray(probs)


def measure_latency(model,tokenizer,rows,max_length):
    import numpy as np
    import torch
    predict(model,tokenizer,rows[:1],max_length,batch_size=1)  # warm-up, excluded
    samples=[]
    for row in rows:
        torch.cuda.synchronize()
        start=time.perf_counter()
        predict(model,tokenizer,[row],max_length,batch_size=1)
        torch.cuda.synchronize()
        samples.append((time.perf_counter()-start)*1000)
    return dict(unit='milliseconds',batch_size=1,includes='tokenization, host/device transfer, forward, softmax',
                excludes='model load and one warm-up',n=len(samples),mean=float(np.mean(samples)),
                p50=float(np.percentile(samples,50)),p95=float(np.percentile(samples,95)),per_sample_ms=samples)


def export_predictions(path,rows,probs,threshold):
    with Path(path).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['sample_id','language','scenario_family_id','text','truth','prediction','confidence','accepted','error','conditional_to_explicit'])
        writer.writeheader()
        for r,p in zip(rows,probs,strict=True):
            prediction=LABELS[int(p.argmax())]; confidence=float(p.max())
            writer.writerow(dict(sample_id=r['sample_id'],language=r['language'],scenario_family_id=r['scenario_family_id'],text=r['text'],
                truth=r['label'],prediction=prediction,confidence=confidence,accepted=threshold is not None and confidence>=threshold,
                error=prediction!=r['label'],conditional_to_explicit=r['label']=='conditional_acceptance' and prediction=='explicit_acceptance'))


def assert_provenance(manifest):
    if manifest.get('provenance')!=provenance():
        raise ValueError('STALE_RUN: dataset/review/config/model provenance changed; create a new run')


def labels_for(rows):
    return [LABELS.index(r['label']) for r in rows]
