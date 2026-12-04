"""Recover wheel artifacts from local pip cache; never access the network."""
import hashlib, json, os, pathlib, zipfile
from email.parser import Parser

here = pathlib.Path(__file__).resolve().parent
root = here.parents[2]
manifest = json.loads((root / 'agent-service/producer-checkpoint-manifest.json').read_text(encoding='utf-8'))
paths = manifest['selected_paths'] + [
    'agent-service/evidence/final-review-20261203/completed/final-state.json',
    'agent-service/evidence/final-review-20261203/regression_runner.py.txt',
    'agent-service/evidence/final-review-20261203/sitecustomize.py.txt']
snapshot = {p: hashlib.sha256((root/p).read_bytes()).hexdigest() for p in paths}
if not (here/'before-hashes.json').exists():
    (here/'before-hashes.json').write_text(json.dumps(snapshot, indent=2), encoding='utf-8')
cache = pathlib.Path(os.environ['LOCALAPPDATA'])/'pip/Cache'
wheelhouse = root/'agent-service/.venv/wheelhouse'
wheelhouse.mkdir(parents=True, exist_ok=True)
allowed = {'jsonschema','referencing','httpx2','attrs','jsonschema-specifications','rpds-py',
           'typing-extensions','anyio','certifi','idna','httpcore','httpcore2','h11','truststore'}
records=[]
for p in cache.rglob('*'):
    if not p.is_file() or p.suffix not in ('.body','.whl'): continue
    try:
        with zipfile.ZipFile(p) as z:
            meta = next((n for n in z.namelist() if n.endswith('.dist-info/METADATA')),None)
            if not meta: continue
            m=Parser().parsestr(z.read(meta).decode())
            name=m['Name'].lower().replace('_','-')
            if name not in allowed: continue
            w=Parser().parsestr(z.read(meta.replace('METADATA','WHEEL')).decode())
            tag=w.get_all('Tag')[0]
            filename=meta.split('.dist-info/')[0]+'-'+tag+'.whl'
            data=p.read_bytes()
            (wheelhouse/filename).write_bytes(data)
            records.append(dict(name=name,version=m['Version'],filename=filename,
                                source=str(p),sha256=hashlib.sha256(data).hexdigest()))
    except zipfile.BadZipFile: pass
(here/'local-artifacts.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
print(json.dumps(records,indent=2))
