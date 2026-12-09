"""Recover exact pinned policy bytes only in a disposable estimator package copy."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

SERVICE=Path(__file__).resolve().parents[1]
WORKTREE=SERVICE.parent

def verify_isolated(git_blob_root=None):
    source=SERVICE/'estimator'
    root=WORKTREE/'.release-local'
    root.mkdir(exist_ok=True)
    pins_tree=ast.parse((source/'references/policy-loader-source.txt').read_text(encoding='utf-8-sig'))
    pins=next(ast.literal_eval(n.value) for n in pins_tree.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='PINS' for x in n.targets))
    evidence=[]
    with tempfile.TemporaryDirectory(prefix='estimator-eol-',dir=root) as folder:
        target=Path(folder)/'estimator'
        shutil.copytree(source,target,ignore=shutil.ignore_patterns('__pycache__'))
        for name,(_,expected) in pins.items():
            relative='agent-service/estimator/references/'+name+'.md'
            raw=(WORKTREE/relative).read_bytes()
            # A sealed QA export has no .git. Its builder archives exact base Git blobs.
            # Both checkout equality and the original fixed pin remain mandatory.
            blob=((Path(git_blob_root)/relative).read_bytes() if git_blob_root is not None
                  else subprocess.check_output(['git','show','HEAD:'+relative],cwd=WORKTREE))
            normalized=blob.replace(b'\r\n',b'\n')
            if raw!=blob or sha256(normalized).hexdigest()!=expected:
                raise ValueError('ORIGINAL_BYTES_NOT_PROVEN')
            (target/'references'/(name+'.md')).write_bytes(normalized)
            evidence.append(dict(path=relative,git_blob_sha256=sha256(blob).hexdigest(),
                restored_sha256=sha256(normalized).hexdigest(),existing_pin=expected,source_modified=False))
        code='''import json,sys
from pathlib import Path
sys.path[:0]=[sys.argv[1],sys.argv[2]]
from integration.extended_native import build_synthetic_context,run_estimator
from estimator.workflow import check_policy
from estimator.contracts import ContractError,ROOT
payload=build_synthetic_context('A')
result=run_estimator({**payload,'key':'isolated-policy-proof'})
p=ROOT/'references/POL-01.md'
p.write_bytes(p.read_bytes()+b'\\nTAMPERED')
try:
 check_policy(payload['context'])
 tamper='FAIL'
except ContractError as e:
 tamper=e.code
print(json.dumps({'normal':result['result']['status'],'can_submit_estimate':result['result']['can_submit_estimate'],'tamper':tamper}))
'''
        completed=subprocess.run([sys.executable,'-I','-B','-c',code,folder,str(SERVICE)],capture_output=True,text=True,timeout=20)
        if completed.returncode: raise RuntimeError('ISOLATED_ESTIMATOR_TEST_FAILED')
        result=json.loads(completed.stdout)
        if result!={'normal':'MOCK_DRAFT_READY','can_submit_estimate':False,'tamper':'POLICY_INVALID'}:
            raise RuntimeError('POLICY_VERIFICATION_FAILED')
    return {'scope':'DISPOSABLE_COPY_ONLY','result':result,'policies':evidence,'fixed_hash_changed':False,'production_policy_changed':False}

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--git-blob-root', type=Path)
    result=verify_isolated(parser.parse_args().git_blob_root)
    (Path(__file__).parent/'evidence/step04-estimator-recovery.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result['result']))
