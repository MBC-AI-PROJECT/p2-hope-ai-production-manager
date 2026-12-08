"""Offline real GPU smoke test; never trains or reports model accuracy."""
from .runtime import configure
configure()

import importlib.metadata
import platform
import socket
import sys
import time
import torch
from .runtime import load_model, freeze_encoder
from .core import ROOT, MODEL_ID, REVISION, validate_input, write_json


def main():
    started=time.perf_counter()
    torch.manual_seed(42)
    assert torch.cuda.is_available(), 'CUDA unavailable: no CPU reinstall or fallback'
    torch.cuda.reset_peak_memory_stats()
    a=torch.tensor([[1.,2.],[3.,4.]],device='cuda')
    assert torch.equal(a@a,torch.tensor([[7.,10.],[15.,22.]],device='cuda'))
    attempts=[]
    original_connect=socket.socket.connect
    original_create=socket.create_connection
    def denied(*args,**kwargs):
        attempts.append('network_attempt')
        raise RuntimeError('Network blocked during offline verification')
    socket.socket.connect=denied
    socket.create_connection=denied
    try:
        tokenizer,model=load_model()
        from transformers import AutoTokenizer
        snapshot=ROOT/'model-cache/hub/models--distilbert--distilbert-base-multilingual-cased/snapshots'/REVISION
        slow=AutoTokenizer.from_pretrained(str(snapshot),use_fast=False,local_files_only=True,trust_remote_code=False)
        token_probes=['자막을 더 크게 수정해 주세요.', 'I accept the proposal without changes.', '승인? 조건을 먼저 확인합니다.', 'English english 2026!']
        assert type(tokenizer.backend_tokenizer.model).__name__=='WordPiece'
        assert tokenizer(token_probes)['input_ids']==slow(token_probes)['input_ids']
        trainable=freeze_encoder(model)
        assert trainable and all(not p.requires_grad for p in model.distilbert.parameters())
        model.to('cuda').eval()
        texts=[validate_input('자막을 더 크게 수정해 주세요.'),validate_input('I accept the proposal without changes.')]
        inputs=tokenizer(texts,padding=True,truncation=True,max_length=128,return_tensors='pt').to('cuda')
        with torch.inference_mode():
            logits=model(**inputs).logits
        torch.cuda.synchronize()
        assert list(logits.shape)==[2,6] and torch.isfinite(logits).all().item()
        invalid=0
        for value in ['', '  ', None, 4, [], {}]:
            try:
                validate_input(value)
            except ValueError:
                invalid+=1
            else:
                raise AssertionError('invalid input accepted')
        try:
            validate_input('신규 영상 제작을 문의합니다.',scope='new_production_inquiry')
        except ValueError:
            pass
        else:
            raise AssertionError('out of scope accepted')
        assert not attempts
        report=dict(status='PASS',python=sys.version,executable=sys.executable,base_prefix=sys.base_prefix,
            platform=platform.platform(),packages={p:importlib.metadata.version(p) for p in
                ['torch','transformers','huggingface-hub','accelerate','scikit-learn']},
            cuda_runtime=torch.version.cuda,cuda_available=torch.cuda.is_available(),
            gpu=torch.cuda.get_device_name(0),compute_capability=list(torch.cuda.get_device_capability(0)),
            tensor_matmul='PASS',model_id=MODEL_ID,revision=REVISION,trust_remote_code=False,
            offline=True,network_guard='socket.connect and create_connection denied',network_attempts=len(attempts),
            tokenizer_loaded=True,tokenizer_backend='WordPiece',fast_slow_tokenizer_parity=True,
            languages=['ko','en'],logits_shape=list(logits.shape),finite_logits=True,
            invalid_inputs_rejected=invalid,out_of_scope_rejected=True,
            total_parameters=sum(p.numel() for p in model.parameters()),trainable_parameters=sum(p.numel() for p in trainable),
            peak_cuda_allocated_bytes=torch.cuda.max_memory_allocated(),peak_cuda_reserved_bytes=torch.cuda.max_memory_reserved(),
            duration_seconds=time.perf_counter()-started,training_executed=False,classification_accuracy='NOT_EVALUATED: random untrained head')
    finally:
        socket.socket.connect=original_connect
        socket.create_connection=original_create
    write_json(ROOT/'docs/bert/evidence/gpu-offline-verification.json',report)
    print(report)


if __name__=='__main__':
    main()
