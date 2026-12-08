"""Download exactly the pinned public files, then record SHA256 evidence."""
from .runtime import configure
configure(offline=False)

import json
import hashlib
import urllib.request
from pathlib import Path
from .core import ROOT, MODEL_ID, REVISION, file_hash, write_json

ALLOWED = ("config.json","model.safetensors","tokenizer.json","tokenizer_config.json","vocab.txt","README.md")


def main():
    url=f"https://huggingface.co/api/models/{MODEL_ID}/revision/{REVISION}?blobs=true"
    with urllib.request.urlopen(url,timeout=60) as response:
        meta=json.load(response)
    if meta["sha"] != REVISION:
        raise RuntimeError("Revision mismatch")
    official={f['rfilename']:f for f in meta['siblings']}
    # Plain files avoid Windows symlink privilege errors; existing pinned files
    # are verified and reused, never silently replaced.
    snapshot=ROOT/'model-cache/hub/models--distilbert--distilbert-base-multilingual-cased/snapshots'/REVISION
    snapshot.mkdir(parents=True,exist_ok=True)
    files=[]
    for name in ALLOWED:
        path=snapshot/name
        if not path.exists():
            with urllib.request.urlopen(f'https://huggingface.co/{MODEL_ID}/resolve/{REVISION}/{name}',timeout=120) as response:
                with path.with_suffix(path.suffix+'.part').open('wb') as output:
                    while chunk := response.read(1024*1024):
                        output.write(chunk)
            path.with_suffix(path.suffix+'.part').replace(path)
        digest=file_hash(path)
        size=path.stat().st_size
        if size != official[name]['size']:
            raise RuntimeError(f"Size mismatch: {name}")
        lfs=official[name].get('lfs',{})
        if lfs.get('sha256') and lfs['sha256'] != digest:
            raise RuntimeError(f"LFS SHA mismatch: {name}")
        if not lfs and official[name].get('blobId'):
            git_digest=hashlib.sha1(f'blob {size}\0'.encode()+path.read_bytes()).hexdigest()
            if git_digest != official[name]['blobId']:
                raise RuntimeError(f'Git blob SHA mismatch: {name}')
        files.append(dict(name=name,bytes=size,sha256=digest,official_lfs_sha256=lfs.get('sha256')))
    actual={p.name for p in snapshot.iterdir() if p.is_file()}
    if actual != set(ALLOWED):
        raise RuntimeError(f"Unexpected files: {actual}")
    report=dict(model_id=MODEL_ID,revision=REVISION,license=meta.get('cardData',{}).get('license'),
                metadata_url=url,snapshot=str(snapshot.relative_to(ROOT)),files=files,
                total_bytes=sum(f['bytes'] for f in files),trust_remote_code=False,
                download_method='Pinned HTTPS resolve URLs, ordinary files; existing files verified and reused',
                excluded_formats=['TensorFlow','ONNX','pytorch_model.bin'])
    write_json(ROOT/"docs/bert/evidence/model-manifest.json",report)
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    main()
