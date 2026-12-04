"""Single-host persistent safety gate. No model, Backend, database or network IO.

Private state is deliberately not portable/recoverable as a live approval.
Checksums detect accidental corruption, not a malicious local administrator.
"""
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import threading
import time
import uuid

from agent_runtime import canonical_hash
from communication_agent import AgentError, unique_object


class SafetyError(AgentError):
    def __init__(self,code):super().__init__(code,'Producer safety gate stopped: '+code)


def need(ok,code):
    if not ok:raise SafetyError(code)


def money(value):
    try:
        need(isinstance(value,(str,Decimal)),'LEDGER_INVALID');n=Decimal(value)
        need(n.is_finite() and n>=0,'LEDGER_INVALID');return n
    except (ValueError,ArithmeticError):raise SafetyError('LEDGER_INVALID') from None


def utc():return datetime.now(timezone.utc)


def private_root():
    need(os.name=='nt' and bool(os.environ.get('LOCALAPPDATA')),'PRIVATE_PATH_REQUIRED')
    return Path(os.environ['LOCALAPPDATA'])/'TEAM_HOPE'/'ProducerLiveSafety'


def verify_private_directory(root):
    """Operator provisions ACL. Never weaken or silently create live state roots."""
    need(root.is_absolute() and root.is_dir(),'PRIVATE_PATH_REQUIRED')
    for p in (root,*root.parents):
        need(not p.is_symlink() and not getattr(p,'is_junction',lambda:False)(),'PRIVATE_PATH_REQUIRED')
    if os.name=='nt':
        need(root.resolve()==private_root().resolve(),'PRIVATE_PATH_REQUIRED')
        # Read ACL only. Only current user, SYSTEM and Administrators may have access.
        literal=str(root).replace("'","''")
        command="$ErrorActionPreference='Stop'; $a=Get-Acl -LiteralPath '"+literal+"'; $u=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value; $ok=$a.AreAccessRulesProtected; foreach($r in $a.Access){$s=$r.IdentityReference.Translate([Security.Principal.SecurityIdentifier]).Value; if($r.AccessControlType -eq 'Allow' -and $s -notin @($u,'S-1-5-18','S-1-5-32-544')){$ok=$false}}; if($ok){'PRIVATE_OK'}else{exit 3}"
        try:r=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',command],capture_output=True,timeout=10,check=False)
        except Exception:raise SafetyError('PRIVATE_ACL_REQUIRED') from None
        need(r.returncode==0 and r.stdout.decode(errors='replace').strip()=='PRIVATE_OK','PRIVATE_ACL_REQUIRED')
    else:need(root.stat().st_mode & 0o077==0,'PRIVATE_ACL_REQUIRED')


def load_private_approval(path):
    root=private_root();verify_private_directory(root);p=Path(path)
    need(p.is_file() and not p.is_symlink() and p.parent.resolve()==root.resolve() and p.stat().st_size<=65536,'PRIVATE_APPROVAL_REQUIRED')
    try:return json.loads(p.read_text(encoding='utf-8'),object_pairs_hook=unique_object)
    except Exception:raise SafetyError('APPROVAL_INVALID') from None


class SafetyGate:
    """One process owns one consumed experiment; no automatic resume/refund."""
    def __init__(self,root,approval,scope,*,test_only=False):
        self.root=Path(root);self.test_only=test_only
        need(type(test_only) is bool,'SAFETY_CONFIG_INVALID')
        if not test_only:verify_private_directory(self.root)
        else:need(self.root.is_dir() and not self.root.is_symlink(),'PRIVATE_PATH_REQUIRED')
        self.approval=json.loads(json.dumps(approval));self.scope=json.loads(json.dumps(scope))
        self.scope_hash=canonical_hash(scope);self.pid=os.getpid();self.owner=uuid.uuid4().hex
        self.lock=threading.RLock();self.claimed=False;self.started=time.monotonic();self.halted=False
        need(set(approval)=={'approved','experiment_id','scope_hash','expires_at','operator_reference'},'APPROVAL_INVALID')
        try:identifier=uuid.UUID(approval['experiment_id'])
        except Exception:raise SafetyError('EXPERIMENT_ID_INVALID') from None
        need(identifier.version==4 and str(identifier)==approval['experiment_id'],'EXPERIMENT_ID_INVALID')
        self.id=str(identifier);self.marker=self.root/(self.id+'.consumed.json');self.path=self.root/(self.id+'.ledger.json')
        self.approval_hash=canonical_hash(approval)
        need(set(scope)>= {'provider','model','limits','budget','batch_seconds','cases','price_date','source_hashes'},'SAFETY_CONFIG_INVALID')
        seconds=scope['batch_seconds'];need(type(seconds) in (int,float) and math.isfinite(seconds) and 0<seconds<=240,'SAFETY_CONFIG_INVALID')
        self.seconds=seconds;self.max_requests=scope['budget']['max_requests'];self.max_usd=money(scope['budget']['max_usd'])
        self.case_usd=money(scope['limits']['case_usd']);self.case_requests=scope['limits']['max_model_calls']
        need(type(self.max_requests) is int and 0<self.max_requests<=10 and 0<self.max_usd<=Decimal('3.00'),'SAFETY_CONFIG_INVALID')
        need(type(self.case_requests) is int and 0<self.case_requests<=5 and 0<self.case_usd<=Decimal('1.30'),'SAFETY_CONFIG_INVALID')
        need(1<=len(scope['cases'])<=2 and len({c['input_hash'] for c in scope['cases']})==len(scope['cases']),'SAFETY_CONFIG_INVALID')
        self.inputs={c['input_hash'] for c in scope['cases']};self.check()

    def check(self):
        need(not self.halted,'EXPERIMENT_HALTED')
        need(os.getpid()==self.pid,'APPROVAL_OWNER_INVALID')
        need(self.approval['approved'] is True,'LIVE_NOT_APPROVED')
        need(self.approval['scope_hash']==self.scope_hash and canonical_hash(self.scope)==self.scope_hash and canonical_hash(self.approval)==self.approval_hash,'APPROVAL_SCOPE_INVALID')
        ref=self.approval['operator_reference'];need(isinstance(ref,str) and 1<=len(ref)<=80,'APPROVAL_INVALID')
        try:expiry=datetime.fromisoformat(self.approval['expires_at'].replace('Z','+00:00'))
        except Exception:raise SafetyError('APPROVAL_EXPIRED') from None
        need(expiry.tzinfo is not None and utc()<expiry,'APPROVAL_EXPIRED')
        self.remaining()

    def remaining(self):
        remaining=self.seconds-(time.monotonic()-self.started)
        need(remaining>0,'BATCH_TIMEOUT');return remaining

    def check_adapter(self,provider,inp,limits,budget):
        self.check();key=canonical_hash(inp)
        need(provider==self.scope['provider'] and key in self.inputs and asdict(limits)==self.scope['limits'] and
             budget.config_hash==canonical_hash(self.scope['budget']),'APPROVAL_SCOPE_INVALID')
        return key

    @contextmanager
    def _locked(self):
        with self.lock:
            f=None;locked=False
            try:
                lockpath=self.root/(self.id+'.lock')
                need(not lockpath.is_symlink(),'LEDGER_INVALID')
                f=open(lockpath,'a+b');f.seek(0,2)
                if f.tell()==0:f.write(b'0');f.flush();os.fsync(f.fileno())
                f.seek(0)
                if os.name=='nt':
                    import msvcrt
                    msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
                else:
                    import fcntl
                    fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
                locked=True;yield
            except SafetyError:
                self.halted=True;raise
            except Exception:
                self.halted=True;raise SafetyError('LEDGER_UNAVAILABLE') from None
            finally:
                if f:
                    if locked:
                        try:
                            f.seek(0)
                            if os.name=='nt':
                                import msvcrt
                                msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
                            else:
                                import fcntl
                                fcntl.flock(f.fileno(),fcntl.LOCK_UN)
                        except OSError:pass
                    f.close()

    def _read(self,path):
        try:
            need(path.is_file() and not path.is_symlink() and path.stat().st_size<=1000000,'LEDGER_INVALID')
            data=json.loads(path.read_text(encoding='utf-8'),object_pairs_hook=unique_object)
            need(set(data)=={'body','checksum'} and canonical_hash(data['body'])==data['checksum'],'LEDGER_INVALID')
            return data['body']
        except SafetyError:raise
        except Exception:raise SafetyError('LEDGER_INVALID') from None

    def _write(self,path,body,*,exclusive=False):
        data=json.dumps(dict(body=body,checksum=canonical_hash(body)),ensure_ascii=False,allow_nan=False).encode()
        target=path if exclusive else path.with_name(path.name+'.'+uuid.uuid4().hex+'.pending')
        fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        if not exclusive:os.replace(target,path)
        # On Windows file fsync + same-volume replace; power-loss durability is FS dependent.

    def _state(self,*,owner=True):
        marker=self._read(self.marker)
        need(marker==dict(experiment_id=self.id,approval_hash=self.approval_hash,scope_hash=self.scope_hash),'LEDGER_INVALID')
        state=self._read(self.path)
        need(set(state)=={'experiment_id','scope_hash','owner','requests'} and state['experiment_id']==self.id and state['scope_hash']==self.scope_hash,'LEDGER_INVALID')
        need(isinstance(state['owner'],str) and len(state['owner'])==32 and isinstance(state['requests'],list),'LEDGER_INVALID')
        if owner:need(self.claimed and state['owner']==self.owner,'APPROVAL_CONSUMED')
        total=Decimal(0);by_case={};counts={}
        for index,row in enumerate(state['requests'],1):
            need(set(row)=={'id','case','reserved_usd','phase','usage'} and row['id']==index and row['case'] in self.inputs and row['phase'] in ('reserved','dispatched'),'LEDGER_INVALID')
            cost=money(row['reserved_usd']);need(cost>0,'LEDGER_INVALID');total+=cost
            key=row['case'];by_case[key]=by_case.get(key,Decimal(0))+cost;counts[key]=counts.get(key,0)+1
            if row['usage'] is not None:
                u=row['usage'];need(isinstance(u,dict) and set(u)=={'estimated_usd','input_tokens','output_tokens','reasoning_tokens'},'LEDGER_INVALID')
                money(u['estimated_usd']);need(all(type(u[k]) is int and u[k]>=0 for k in ('input_tokens','output_tokens','reasoning_tokens')),'LEDGER_INVALID')
        need(len(state['requests'])<=self.max_requests and total<=self.max_usd and all(v<=self.case_usd for v in by_case.values()) and all(v<=self.case_requests for v in counts.values()),'LEDGER_INVALID')
        return state

    def reserve(self,key,cost):
        self.check();cost=money(cost);need(key in self.inputs and cost>0,'APPROVAL_SCOPE_INVALID')
        with self._locked():
            self.check()
            if not self.claimed:
                if self.marker.exists():
                    self._state(owner=False);raise SafetyError('APPROVAL_CONSUMED')
                need(not self.path.exists(),'LEDGER_INVALID')
                self._write(self.marker,dict(experiment_id=self.id,approval_hash=self.approval_hash,scope_hash=self.scope_hash),exclusive=True)
                self._write(self.path,dict(experiment_id=self.id,scope_hash=self.scope_hash,owner=self.owner,requests=[]))
                self.claimed=True
            state=self._state();rows=state['requests'];case=[r for r in rows if r['case']==key]
            need(len(rows)<self.max_requests and sum((money(r['reserved_usd']) for r in rows),Decimal(0))+cost<=self.max_usd,'EXPERIMENT_BUDGET_LIMIT')
            need(len(case)<self.case_requests and sum((money(r['reserved_usd']) for r in case),Decimal(0))+cost<=self.case_usd,'CASE_BUDGET_LIMIT')
            rows.append(dict(id=len(rows)+1,case=key,reserved_usd=str(cost),phase='reserved',usage=None));self._write(self.path,state)
            self.check();return len(rows)

    def dispatch(self,request_id):
        with self._locked():
            self.check();state=self._state();need(type(request_id) is int and 1<=request_id<=len(state['requests']),'LEDGER_INVALID')
            row=state['requests'][request_id-1];need(row['phase']=='reserved','REQUEST_ALREADY_DISPATCHED')
            row['phase']='dispatched';self._write(self.path,state);self.check()

    def record_usage(self,request_id,usage):
        # Persist known usage even if the deadline/approval expires while awaiting response.
        with self._locked():
            need(os.getpid()==self.pid,'APPROVAL_OWNER_INVALID');state=self._state()
            need(type(request_id) is int and 1<=request_id<=len(state['requests']),'LEDGER_INVALID')
            row=state['requests'][request_id-1];need(row['phase']=='dispatched' and row['usage'] is None,'LEDGER_INVALID')
            u={k:usage[k] for k in ('estimated_usd','input_tokens','output_tokens','reasoning_tokens')}
            money(u['estimated_usd']);need(all(type(u[k]) is int and u[k]>=0 for k in ('input_tokens','output_tokens','reasoning_tokens')),'LEDGER_INVALID')
            row['usage']=u;self._write(self.path,state)

    def verify_dispatch(self,request_id):
        """Re-read durable authorization immediately before opening HTTP transport."""
        with self._locked():
            self.check();state=self._state()
            need(type(request_id) is int and 1<=request_id<=len(state['requests']),'LEDGER_INVALID')
            need(state['requests'][request_id-1]['phase']=='dispatched' and state['requests'][request_id-1]['usage'] is None,'LEDGER_INVALID')

    def inspect(self):
        """Read-only persisted totals; never takes ownership or resumes approval."""
        with self._locked():
            state=self._state(owner=False);rows=state['requests']
            return dict(requests=len(rows),reserved_usd=str(sum((money(r['reserved_usd']) for r in rows),Decimal(0))),
                        estimated_usd=str(sum((money(r['usage']['estimated_usd']) for r in rows if r['usage']),Decimal(0))),
                        uncertain_requests=sum(r['usage'] is None for r in rows),approval_consumed=True)


def experiment_scope(provider,model,limits,budget,cases,batch_seconds,price_date):
    root=Path(__file__).parent
    sources=['producer_live_adapter.py','producer_live_runtime.py','producer_live_experiment.py','producer_live_safety.py',
             'producer_runtime.py','producer_runtime_tools.py','producer_plan_mapper.py','producer_runtime_policy.json','producer_provider_common.py']
    return dict(provider=provider,model=model,limits=asdict(limits),budget=dict(max_requests=budget.max_requests,max_usd=str(budget.max_usd)),
        batch_seconds=batch_seconds,price_date=price_date,cases=[dict(case_id=c['case_id'],input_hash=canonical_hash(c['input']),backend_hash=canonical_hash(c['backend'])) for c in cases],
        source_hashes={p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in sources})
