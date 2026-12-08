"""Verify the saved checkpoint offline without reopening the test dataset."""
from .runtime import configure
configure()
import json
import socket
import time
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from .core import ROOT, file_hash, validate_input, write_json
from .pipeline import output_path, require_completed_run, require_completed_evaluation


def main():
    run = output_path('head-seed42')
    require_completed_run(run)
    require_completed_evaluation(run)
    manifest = json.loads((run/'manifest.json').read_text(encoding='utf-8'))
    best = run/'best'
    assert {p.name: file_hash(p) for p in best.iterdir() if p.is_file()} == manifest['checkpoint_sha256']
    attempts = []
    def denied(*args, **kwargs):
        attempts.append('blocked')
        raise RuntimeError('Network denied during trained checkpoint verification')
    old_connect, old_create = socket.socket.connect, socket.create_connection
    socket.socket.connect = denied
    socket.create_connection = denied
    started = time.perf_counter()
    try:
        assert torch.cuda.is_available()
        tokenizer = AutoTokenizer.from_pretrained(best, local_files_only=True, trust_remote_code=False, fix_mistral_regex=False)
        model = AutoModelForSequenceClassification.from_pretrained(best, local_files_only=True, trust_remote_code=False, use_safetensors=True).to('cuda').eval()
        texts = ['자막 크기를 수정해 주세요.', 'I accept this proposal without changes.']
        encoded = tokenizer([validate_input(t) for t in texts], padding=True, truncation=True, max_length=128, return_tensors='pt').to('cuda')
        with torch.inference_mode():
            logits = model(**encoded).logits
            repeated = model(**encoded).logits
        assert list(logits.shape) == [2, 6] and torch.isfinite(logits).all().item()
        assert torch.equal(logits, repeated)
        saved_logits = logits.cpu()
        del model
        torch.cuda.empty_cache()
        reloaded = AutoModelForSequenceClassification.from_pretrained(best, local_files_only=True, trust_remote_code=False, use_safetensors=True).to('cuda').eval()
        with torch.inference_mode():
            reloaded_logits = reloaded(**encoded).logits.cpu()
        assert torch.equal(saved_logits, reloaded_logits)
        invalid_count = 0
        for value in ['', '  ', None, 4, [], {}]:
            try:
                validate_input(value)
            except ValueError:
                invalid_count += 1
            else:
                raise AssertionError('Invalid input accepted')
        try:
            validate_input('New production inquiry', scope='new_production_inquiry')
        except ValueError:
            scope_rejected = True
        else:
            raise AssertionError('Unsupported scope accepted')
        assert not attempts
        report = dict(status='PASS', checkpoint_sha256=manifest['checkpoint_sha256'],
            gpu=torch.cuda.get_device_name(0), cuda_runtime=torch.version.cuda,
            offline=True, network_attempts=len(attempts), network_guard='socket.connect/create_connection denied',
            shape=list(saved_logits.shape), finite_logits=True, repeat_exact_match=True, reload_exact_match=True,
            invalid_inputs_rejected=invalid_count, caller_declared_scope_rejected=scope_rejected,
            logits=saved_logits.tolist(), duration_seconds=time.perf_counter()-started,
            test_set_reopened=False, accuracy_evaluated=False)
    finally:
        socket.socket.connect, socket.create_connection = old_connect, old_create
    write_json(ROOT/'docs/bert/evidence/trained-offline-verification.json', report)
    print(json.dumps(report, ensure_ascii=True))


if __name__ == '__main__':
    main()
