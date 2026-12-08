"""Read-only comparison of protected worktrees; writes evidence only here."""
import json
import os
import shutil
import subprocess
from pathlib import Path
from .core import ROOT,file_hash,write_json


def git(path,*args):
    result=subprocess.run(['git','-c',f'safe.directory={path}','-c','core.quotepath=false','-C',str(path),*args],
        env=dict(os.environ,GIT_OPTIONAL_LOCKS='0'),capture_output=True,text=True,encoding='utf-8',check=True)
    return result.stdout


def main():
    before=json.loads((ROOT/'docs/bert/evidence/protection-before.json').read_text(encoding='utf-8-sig'))
    results=[]
    for saved in before:
        path=Path(saved['path'])
        now_paths=git(path,'ls-files','-z','--cached','--others','--exclude-standard').split('\0')
        current={name:file_hash(path/name).upper() for name in now_paths if name and (path/name).is_file()}
        previous={item['path']:item['sha256'] for item in saved['files']}
        changes=[name for name,value in previous.items() if current.get(name)!=value]
        additions=sorted(set(current)-set(previous))
        status=git(path,'status','--porcelain').splitlines()
        head=git(path,'rev-parse','HEAD').strip()
        results.append(dict(worktree=path.name,tracked_and_untracked_files=len(previous),changed_or_missing=changes,
            added=additions,head_before=saved['head'],head_after=head,status_before=saved['status'],status_after=status,
            passed=not changes and not additions and head==saved['head'] and status==saved['status']))
    expected_root_changes={'.gitignore','README.md','CHANGES.md'}
    changed=git(ROOT,'diff','--name-only').splitlines()
    unrelated=[f for f in changed if f not in expected_root_changes and not f.startswith(('experiments/communication_bert/','docs/bert/'))]
    status=git(ROOT,'status','--short')
    write_json(ROOT/'docs/bert/evidence/protection-after.json',dict(status='PASS' if all(r['passed'] for r in results) and not unrelated else 'FAIL',
        protected_worktrees=results,unexpected_tracked_changes=unrelated,scope_note='Tracked and nonignored untracked files hashed. Ignored external virtualenv contents were not fingerprinted; no commands wrote to them.'))
    sizes={}
    for name in ['.venv-bert','model-cache','experiments/communication_bert','docs/bert','outputs/bert','temp']:
        files=[p for p in (ROOT/name).rglob('*') if p.is_file()]
        sizes[name]=dict(files=len(files),logical_bytes=sum(p.stat().st_size for p in files))
    disk=shutil.disk_usage(ROOT)
    write_json(ROOT/'docs/bert/evidence/disk-usage.json',dict(directory_sizes=sizes,
        workspace_logical_bytes=sum(p.stat().st_size for p in ROOT.rglob('*') if p.is_file()),
        drive_total_bytes=disk.total,drive_used_bytes=disk.used,drive_free_bytes=disk.free,
        measurement='Actual file lengths, not NTFS allocated clusters; temporary and documentation sizes may change on later verification'))
    write_json(ROOT/'docs/bert/evidence/git-final.json',dict(branch=git(ROOT,'branch','--show-current').strip(),
        head=git(ROOT,'rev-parse','HEAD').strip(),git_dir=git(ROOT,'rev-parse','--git-dir').strip(),
        common_dir=git(ROOT,'rev-parse','--git-common-dir').strip(),status=status.splitlines(),
        worktrees=git(ROOT,'worktree','list','--porcelain'),commit_push_merge_executed=False))
    print('Protection:', 'PASS' if all(r['passed'] for r in results) and not unrelated else 'FAIL')
    print(json.dumps(sizes,indent=2))
    if not all(r['passed'] for r in results) or unrelated:
        raise SystemExit(1)


if __name__=='__main__':
    main()
