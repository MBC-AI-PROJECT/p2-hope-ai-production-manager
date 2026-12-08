"""Final held-out test evaluation; uses the saved validation threshold unchanged."""
from .runtime import configure
configure()

import argparse
import json
import sys
from .core import ROOT,file_hash,write_json
from .pipeline import prepared_inputs,output_path,assert_provenance,validate_config,predict,labels_for,measure_latency,export_predictions,require_completed_run,validate_selection,reserve_final_test,assert_test_unopened,provenance


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-name',default='head-seed42')
    parser.add_argument('--allow-final-test',action='store_true',help='explicitly unseal held-out test after validation decisions are fixed')
    args=parser.parse_args(argv)
    rows,_,inputs_provenance=prepared_inputs()
    if not args.allow_final_test:
        raise ValueError('FINAL_TEST_LOCKED: pass --allow-final-test only after review and validation decisions are fixed')
    run=output_path(args.run_name)
    manifest_path=run/'manifest.json'
    if not manifest_path.is_file():
        raise ValueError('TRAINING_REQUIRED: trained manifest missing')
    manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
    require_completed_run(run)
    assert_provenance(manifest)
    from .accelerated import verify_frozen_artifact
    frozen_path=ROOT/'outputs/bert/dataset-manifests'/f'{args.run_name}.json'
    verify_frozen_artifact(frozen_path,manifest.get('dataset_manifest_sha256'),rows,inputs_provenance)
    if manifest.get('status')!='TRAINED' or manifest.get('test_used') is not False:
        raise ValueError('invalid trained manifest')
    config=validate_config(manifest['config'])
    if config!=json.loads((ROOT/'experiments/communication_bert/config.json').read_text()):
        raise ValueError('checkpoint configuration mismatch')
    best=run/'best'
    actual={p.name:file_hash(p) for p in best.iterdir() if p.is_file()}
    if actual!=manifest['checkpoint_sha256']:
        raise ValueError('checkpoint integrity mismatch')
    selection=manifest['threshold_selection']
    threshold=validate_selection(selection)
    assert_test_unopened(rows)
    result_path=run/'final-test'
    if result_path.exists():
        raise ValueError('TEST_ALREADY_OPENED: final-test output exists; do not tune against held-out results')
    import torch
    from transformers import AutoModelForSequenceClassification,AutoTokenizer
    from .metrics import summarize
    if not torch.cuda.is_available():
        raise RuntimeError('CUDA required')
    tokenizer=AutoTokenizer.from_pretrained(best,local_files_only=True,trust_remote_code=False,fix_mistral_regex=False)
    model=AutoModelForSequenceClassification.from_pretrained(best,local_files_only=True,trust_remote_code=False,use_safetensors=True).to('cuda').eval()
    test_rows=[r for r in rows if r['split']=='test']
    if inputs_provenance!=provenance():
        raise ValueError('INPUT_CHANGED: input changed during model setup')
    verify_frozen_artifact(frozen_path,manifest['dataset_manifest_sha256'],rows,inputs_provenance)
    reserve_final_test(rows,args.run_name)
    result_path.mkdir(exist_ok=False) # mark opened even if execution later fails
    write_json(result_path/'opened.json',dict(manifest_sha256=file_hash(manifest_path),selection_split='validation'))
    torch.cuda.reset_peak_memory_stats()
    probabilities=predict(model,tokenizer,test_rows,config['max_length'],batch_size=config['batch_size'])
    metrics=summarize(labels_for(test_rows),probabilities,threshold)
    metrics['latency']=measure_latency(model,tokenizer,test_rows,config['max_length'])
    metrics['peak_cuda_allocated_bytes']=torch.cuda.max_memory_allocated()
    metrics['peak_cuda_reserved_bytes']=torch.cuda.max_memory_reserved()
    metrics['split']='test'; metrics['threshold_tuned_on_test']=False
    metrics['by_language']={lang:summarize(labels_for([r for r in test_rows if r['language']==lang]),
        probabilities[[i for i,r in enumerate(test_rows) if r['language']==lang]],threshold) for lang in ('ko','en')}
    write_json(result_path/'metrics.json',metrics)
    export_predictions(result_path/'error-analysis.csv',test_rows,probabilities,threshold)
    write_json(result_path/'completed.json',dict(status='COMPLETE',manifest_sha256=file_hash(manifest_path),
        metrics_sha256=file_hash(result_path/'metrics.json'),predictions_sha256=file_hash(result_path/'error-analysis.csv')))
    print(f'Final evaluation written: {result_path}')


if __name__=='__main__':
    try:
        main()
    except (ValueError,RuntimeError) as exc:
        print(str(exc),file=sys.stderr)
        sys.exit(2)
