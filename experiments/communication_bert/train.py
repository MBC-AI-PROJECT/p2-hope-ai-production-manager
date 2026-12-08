"""Frozen encoder + classification head. Requires all human reviews before loading a model."""
from .runtime import configure
configure()

import argparse
import json
import sys
import time
from .core import ROOT, LABELS, file_hash, write_json
from .pipeline import prepared_inputs,output_path,provenance,setup_seed,predict,labels_for,export_predictions,assert_test_unopened


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-name',default='head-seed42')
    parser.add_argument('--check-only',action='store_true',help='validate review/config prerequisites, never train')
    args=parser.parse_args(argv)
    rows,config,provenance_record=prepared_inputs()  # before model, output and optimizer
    assert_test_unopened(rows)
    destination=output_path(args.run_name)
    if destination.exists():
        raise ValueError('RUN_EXISTS: choose a new run name; no checkpoint overwrite')
    if args.check_only:
        print('PASS: human reviews and configuration ready; training not executed')
        return
    from .accelerated import freeze_for_run,verify_frozen_artifact
    dataset_manifest=freeze_for_run(args.run_name,rows,provenance_record)
    frozen_hash=file_hash(dataset_manifest)
    import torch
    from torch.utils.data import DataLoader
    from .runtime import load_model,freeze_encoder
    from .metrics import summarize,choose_threshold
    if not torch.cuda.is_available():
        raise RuntimeError('CUDA required; no CPU fallback')
    setup_seed(config['seed'])
    tokenizer,model=load_model()
    parameters=freeze_encoder(model)
    model.to('cuda')
    optimizer=torch.optim.AdamW(parameters,lr=config['learning_rate'],weight_decay=config['weight_decay'])
    train_rows=[r for r in rows if r['split']=='train']
    validation_rows=[r for r in rows if r['split']=='validation']
    # Test rows are never tokenized or forwarded during training/selection.
    def collate(batch):
        enc=tokenizer([r['text'] for r in batch],padding=True,truncation=True,max_length=config['max_length'],return_tensors='pt')
        enc['labels']=torch.tensor(labels_for(batch))
        return enc
    generator=torch.Generator().manual_seed(config['seed'])
    loader=DataLoader(train_rows,batch_size=config['batch_size'],shuffle=True,collate_fn=collate,num_workers=0,generator=generator)
    if provenance_record!=provenance():
        raise ValueError('INPUT_CHANGED: input changed during model setup')
    destination.mkdir(parents=True,exist_ok=False)
    best=destination/'best'; best_score=-1.; best_epoch=None; history=[]; started=time.perf_counter()
    write_json(destination/'run-status.json',dict(status='RUNNING',provenance=provenance_record,config=config))
    for epoch in range(1,config['epochs']+1):
        model.train(); model.distilbert.eval()  # frozen encoder also has deterministic dropout behavior
        torch.cuda.reset_peak_memory_stats()
        total_loss=0.; seen=0
        for batch in loader:
            batch={k:v.to('cuda') for k,v in batch.items()}
            optimizer.zero_grad(set_to_none=True)
            loss=model(**batch).loss
            if not torch.isfinite(loss):
                raise RuntimeError('nonfinite training loss')
            loss.backward()
            torch.nn.utils.clip_grad_norm_(parameters,config['max_grad_norm'])
            optimizer.step()
            n=len(batch['labels']); seen+=n; total_loss+=loss.item()*n
        probabilities=predict(model,tokenizer,validation_rows,config['max_length'],batch_size=config['batch_size'])
        metrics=summarize(labels_for(validation_rows),probabilities)
        history.append(dict(epoch=epoch,training_loss=total_loss/seen,validation=metrics,
            peak_cuda_allocated_bytes=torch.cuda.max_memory_allocated(),peak_cuda_reserved_bytes=torch.cuda.max_memory_reserved()))
        write_json(destination/'history.json',history)
        if metrics['macro_f1']>best_score:
            best_score=metrics['macro_f1']; best_epoch=epoch
            model.save_pretrained(best,safe_serialization=True)
            tokenizer.save_pretrained(best)
    from transformers import AutoModelForSequenceClassification,AutoTokenizer
    del optimizer,model
    torch.cuda.empty_cache()
    model=AutoModelForSequenceClassification.from_pretrained(best,local_files_only=True,trust_remote_code=False,use_safetensors=True).to('cuda').eval()
    tokenizer=AutoTokenizer.from_pretrained(best,local_files_only=True,trust_remote_code=False,fix_mistral_regex=False)
    probabilities=predict(model,tokenizer,validation_rows,config['max_length'],batch_size=config['batch_size'])
    selection=choose_threshold(labels_for(validation_rows),probabilities,split='validation')
    checkpoint_hashes={p.name:file_hash(p) for p in best.iterdir() if p.is_file()}
    manifest=dict(status='TRAINED',provenance=provenance_record,config=config,best_epoch=best_epoch,
        dataset_manifest_sha256=frozen_hash,
        best_validation_macro_f1=best_score,threshold_selection=selection,checkpoint_sha256=checkpoint_hashes,
        duration_seconds=time.perf_counter()-started,test_used=False,encoder_frozen=True,
        trainable_parameters=sum(p.numel() for p in parameters),checkpoint_policy='best only, earliest tie; no resume')
    write_json(destination/'validation-metrics.json',summarize(labels_for(validation_rows),probabilities,selection['threshold']))
    export_predictions(destination/'validation-error-analysis.csv',validation_rows,probabilities,selection['threshold'])
    if provenance_record!=provenance():
        raise ValueError('INPUT_CHANGED: input changed during training; run is not eligible for final test')
    verify_frozen_artifact(dataset_manifest,frozen_hash,rows,provenance_record)
    write_json(destination/'manifest.json',manifest)
    write_json(destination/'run-status.json',dict(status='COMPLETE',test_used=False,manifest_sha256=file_hash(destination/'manifest.json')))
    print(f'Training complete: {destination}; final test NOT run')


if __name__=='__main__':
    try:
        main()
    except (ValueError,RuntimeError) as exc:
        print(str(exc),file=sys.stderr)
        sys.exit(2)
