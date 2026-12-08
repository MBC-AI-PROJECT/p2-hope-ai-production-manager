"""Approval-gated bundled BERT run and dataset freeze."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
from collections import Counter
from .core import ROOT,LABELS,write_json,file_hash
from .pipeline import prepared_inputs,output_path,assert_test_unopened


def require_training_approval(approved):
    if approved is not True:
        raise ValueError('TRAINING_APPROVAL_REQUIRED: human review and explicit training/final-test execution approval required')

def frozen_manifest(rows,provenance_record):
    if not rows or any(r.get('label_status')!='human_reviewed' for r in rows):
        raise ValueError('REVIEW_REQUIRED: cannot freeze provisional data for training')
    from .pipeline import validate_effective_labels
    validate_effective_labels(rows)
    payload=json.dumps(rows,ensure_ascii=False,sort_keys=True).encode()
    return dict(status='HUMAN_REVIEWED_FROZEN',effective_dataset_sha256=hashlib.sha256(payload).hexdigest(),
        provenance=provenance_record,labels=list(LABELS),effective_rows=rows,
        counts=dict(Counter(r['split'] for r in rows)),
        comparison_config_sha256=file_hash(ROOT/'experiments/communication_bert/comparison_config.json'),
        comparison_prompt_sha256=file_hash(ROOT/'experiments/communication_bert/comparison_prompt.txt'),
        test_policy='held-out; no fitting/model selection/threshold or prompt tuning')


def freeze_for_run(run_name,rows,provenance_record):
    output_path(run_name)  # validate name
    path=ROOT/'outputs/bert/dataset-manifests'/f'{run_name}.json'
    value=frozen_manifest(rows,provenance_record)
    if path.exists():
        if json.loads(path.read_text(encoding='utf-8'))!=value:
            raise ValueError('FROZEN_MANIFEST_CHANGED: choose a new run after review')
    else:
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('x',encoding='utf-8') as f:
            json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False)
    return path


def verify_frozen_artifact(path,expected_hash,rows,provenance_record):
    if not path.is_file() or file_hash(path)!=expected_hash:
        raise ValueError('FROZEN_MANIFEST_CHANGED: frozen dataset file hash mismatch')
    value=json.loads(path.read_text(encoding='utf-8'))
    if (value.get('provenance')!=provenance_record or value.get('effective_rows')!=rows or
        value.get('comparison_config_sha256')!=file_hash(ROOT/'experiments/communication_bert/comparison_config.json') or
        value.get('comparison_prompt_sha256')!=file_hash(ROOT/'experiments/communication_bert/comparison_prompt.txt')):
        raise ValueError('FROZEN_MANIFEST_CHANGED: data or pre-test comparison specification changed')
    return value


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-name',default='head-seed42')
    parser.add_argument('--execute-approved-training',action='store_true',help='use only after human review AND approval for training plus final test')
    args=parser.parse_args(argv)
    require_training_approval(args.execute_approved_training)
    rows,config,prov=prepared_inputs()
    assert_test_unopened(rows)
    if output_path(args.run_name).exists():
        raise ValueError('RUN_EXISTS: no implicit rerun')
    freeze_for_run(args.run_name,rows,prov)
    commands=[['train','--run-name',args.run_name],['evaluate','--run-name',args.run_name,'--allow-final-test'],
              ['dashboard','--run-name',args.run_name]]
    for module,*tail in commands:
        command=[sys.executable,'-B','-m',f'experiments.communication_bert.{module}',*tail]
        result=subprocess.run(command,cwd=ROOT,env=dict(os.environ,PYTHONUTF8='1',HF_HUB_OFFLINE='1'))
        if result.returncode:
            raise RuntimeError(f'Stopped at {module}; exit={result.returncode}; prior evidence retained, no automatic rerun')
    print('BERT bundle complete; paid LLM/Hybrid API calls were not executed')


if __name__=='__main__':
    try:
        main()
    except (ValueError,RuntimeError) as exc:
        print(str(exc),file=sys.stderr); sys.exit(2)
