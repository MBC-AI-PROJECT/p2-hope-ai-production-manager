"""Local-only runtime configuration. No global environment changes."""
import os
import json
from .core import ROOT


def verify_snapshot(snapshot,manifest):
    from .core import MODEL_ID,REVISION,file_hash
    required={'config.json','model.safetensors','tokenizer.json','tokenizer_config.json','vocab.txt','README.md'}
    files=manifest.get('files',[])
    if (manifest.get('model_id')!=MODEL_ID or manifest.get('revision')!=REVISION
        or manifest.get('license')!='apache-2.0' or {f.get('name') for f in files}!=required or len(files)!=6):
        raise ValueError('MODEL_INTEGRITY: invalid pinned manifest')
    for item in files:
        path=snapshot/item['name']
        if not path.is_file() or path.stat().st_size!=item['bytes'] or file_hash(path)!=item['sha256']:
            raise ValueError(f'MODEL_INTEGRITY: {item["name"]}')


def configure(offline=True):
    paths = {"HF_HOME": ROOT/"model-cache", "HF_HUB_CACHE": ROOT/"model-cache/hub",
             "HF_XET_CACHE": ROOT/"model-cache/xet", "TORCH_HOME": ROOT/"model-cache/torch",
             "TEMP": ROOT/"temp", "TMP": ROOT/"temp"}
    for key,path in paths.items():
        path.mkdir(parents=True,exist_ok=True)
        os.environ[key] = str(path)
    os.environ["HF_HUB_OFFLINE"] = "1" if offline else "0"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"
    os.environ["HF_HUB_DISABLE_XET"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    os.environ.pop("TRANSFORMERS_CACHE",None)


def load_model():
    configure()
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    from .core import MODEL_ID, REVISION, LABELS
    snapshot=ROOT/'model-cache/hub/models--distilbert--distilbert-base-multilingual-cased/snapshots'/REVISION
    verify_snapshot(snapshot,json.loads((ROOT/'docs/bert/evidence/model-manifest.json').read_text(encoding='utf-8')))
    options = dict(revision=REVISION, cache_dir=str(ROOT/"model-cache/hub"),
                   local_files_only=True, trust_remote_code=False, token=False)
    # 4.57.3 misidentifies old local configs without transformers_version as
    # Mistral. This is DistilBERT WordPiece; never apply a Mistral regex rewrite.
    tokenizer = AutoTokenizer.from_pretrained(str(snapshot), fix_mistral_regex=False, **options)
    model = AutoModelForSequenceClassification.from_pretrained(
        str(snapshot), num_labels=6, id2label=dict(enumerate(LABELS)),
        label2id={v:k for k,v in enumerate(LABELS)}, use_safetensors=True, **options)
    return tokenizer,model


def freeze_encoder(model):
    for parameter in model.distilbert.parameters():
        parameter.requires_grad = False
    return [p for p in model.parameters() if p.requires_grad]
