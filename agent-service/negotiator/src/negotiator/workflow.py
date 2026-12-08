"""기존 Operation을 연결하는 Offline Runtime과 로컬 Mock 수신기."""
from pathlib import Path
import json
import sqlite3
import time
import uuid
from .canonical_hash import canonical_hash
from .journal import _Rejected, _json
from .proposal_journal import immutable
from .offline_guard import OfflineMeter, current_counts

ROOT=Path(__file__).resolve().parents[2]


def result_dict(result):
    return dict(status=result.status,result=result.result,error_code=result.error_code)


class Workflow:
    def __init__(self,journal):
        self.journal=journal
        db=journal._connect()
        try:
            db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE IF NOT EXISTS mock_receipts(handoff_id TEXT PRIMARY KEY,payload TEXT NOT NULL,payload_hash TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS mock_subjects(scope_hash TEXT PRIMARY KEY,handoff_id TEXT UNIQUE NOT NULL REFERENCES mock_receipts(handoff_id))')
            db.execute('CREATE TABLE IF NOT EXISTS mock_attempts(sequence INTEGER PRIMARY KEY AUTOINCREMENT,analysis_id TEXT NOT NULL,status TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS workflow_traces(id TEXT PRIMARY KEY,project_id TEXT NOT NULL,payload TEXT NOT NULL,payload_hash TEXT NOT NULL)')
            for row in db.execute('SELECT * FROM mock_receipts'):
                h=json.loads(row['payload'])
                if canonical_hash('record',h)!=row['payload_hash']: raise _Rejected('NEG_MOCK_CONFLICT')
                scope=self._mock_scope(h)
                existing=db.execute('SELECT handoff_id FROM mock_subjects WHERE scope_hash=?',(scope,)).fetchone()
                if existing and existing['handoff_id']!=h['handoff_id']: raise _Rejected('NEG_MOCK_CONFLICT')
                if not existing: db.execute('INSERT INTO mock_subjects VALUES(?,?)',(scope,h['handoff_id']))
            for table,key in (('mock_receipts','handoff_id'),('mock_subjects','scope_hash'),('mock_attempts','sequence'),('workflow_traces','id')):
                immutable(db,table,f'{key}=NEW.{key}')
            db.commit()
        finally:
            if db.in_transaction: db.rollback()
            db.close()

    def _run(self,operation,trace,callback):
        if current_counts() is None:
            with OfflineMeter(): return self._run(operation,trace,callback)
        started=time.perf_counter()
        value=callback()
        try: return self._finish_trace(operation,trace,value,started)
        except (_Rejected,ValueError,KeyError,TypeError,sqlite3.Error,OSError):
            return dict(status='unknown',error_code='NEG_TRACE_WRITE_FAILED',result=None)

    def _finish_trace(self,operation,trace,value,started):
        result=value.get('result') or {}
        if operation in ('analysis','handoff'): trace=result.get('trace') or {}
        elif operation=='review': trace=result.get('review',{}).get('target_trace') or {}
        # 다른 Operation의 trace는 저장 원본에서만 공급한다. 외부 입력은 기록하지 않는다.
        record=dict(trace=trace,operation=operation,mode='offline_mock',
            stages=[dict(stage=operation,status=value['status'],reason=value.get('error_code'))],
            elapsed_ms=round((time.perf_counter()-started)*1000,3),external_calls=current_counts(),
            mock=self.metrics(),journal_status=value['status'],judgment_summary='저장된 계약 검증 결과',
            versions=dict(runtime='negotiator.workflow.v0.1'),result_hash=canonical_hash('record',value))
        if operation=='analysis' and value['status'] in ('committed','duplicate'):
            record['stages']=[dict(stage=name,status='verified') for name in ('reference_trust','input_schema','context_relationships')]
            record['stages'] += [dict(stage=name,status='completed',summary=result.get(field)) for name,field in
                (('response_classification','classification'),('change_analysis','change_assessments'),('impact_analysis','impacts'),('strategy','strategies'),('human_review_gate','review_gate'))]
            record['stages'] += [dict(stage='analysis_proposal_journal',status=value['status']),dict(stage='output_schema',status='verified')]
        elif operation=='handoff' and value['status'] in ('committed','duplicate'):
            record['stages']=[dict(stage=name,status='verified') for name in ('current_context','proposal_integrity','valid_review','output_schema')]+[dict(stage='handoff_journal',status=value['status'])]
        if result.get('validation_codes'): record['validation_codes']=result['validation_codes']
        aid=(result.get('provenance') or {}).get('original_analysis_id') or trace.get('analysis_id')
        record['original_analysis_id']=aid
        if not trace: record['diagnostic_id']='DIAG-'+str(uuid.uuid4())
        if value['status'] in ('committed','duplicate','received') and aid:
            try:
                proposal=self.journal.get_proposal(aid)
                if proposal:
                    binding=proposal['binding']
                    record.update(context_hash=binding['context_bundle']['bundle_hash'],
                        reference=binding['reference_manifest'],binding_hash=canonical_hash('review_binding',binding),
                        review_subject_hash=proposal['subject_hash'],evidence_refs=binding['evidence_refs'],
                        ruleset_version=binding['ruleset_version'],prompt_version=binding['prompt_version'])
                    receipt=(value.get('result') or {}).get('review')
                    if receipt: record.update(review_id=receipt['review_id'],review_version=receipt['review_version'])
                    handoff=(value.get('result') or {}).get('handoff')
                    if handoff: record['review_id']=handoff['review_id']
            except (_Rejected,ValueError,KeyError,sqlite3.Error):
                return dict(status='unknown',error_code='NEG_TRACE_CONTEXT_UNVERIFIED',result=None)
        db=self.journal._connect()
        try:
            db.execute('BEGIN IMMEDIATE')
            record['retry_count']=db.execute("SELECT count(*) FROM workflow_traces WHERE project_id=? AND json_extract(payload,'$.operation')=? AND json_extract(payload,'$.trace.analysis_id')=?",(trace.get('project_id','UNKNOWN'),operation,aid)).fetchone()[0]
            db.execute('INSERT INTO workflow_traces VALUES(?,?,?,?)',(str(uuid.uuid4()),trace.get('project_id','UNKNOWN'),_json(record),canonical_hash('record',record)))
            db.commit()
        except (sqlite3.Error,OSError):
            return dict(status='unknown',error_code='NEG_TRACE_WRITE_FAILED',result=None)
        finally:
            if db.in_transaction: db.rollback()
            db.close()
        return value

    def analyze_case(self,case,expected):
        request,bundle,run,manifest,anchor=case
        return self._run('analysis',{},lambda:result_dict(self.journal.analyze(
            json.dumps(request),json.dumps(bundle),run,manifest,synthetic_test_anchor=anchor,source_root=ROOT/'references',
            expected_current_analysis_id=expected,attempt_id='ATT-'+str(uuid.uuid4()),diagnostic_id='DIAG-'+str(uuid.uuid4()))))

    def review(self,record,key,expected):
        return self._run('review',{},lambda:result_dict(self.journal.submit_review(record,idempotency_key=key,expected_current_analysis_id=expected)))

    def finalize(self,aid,key,subject_hash):
        return self._run('handoff',{},lambda:result_dict(self.journal.finalize_handoff(aid,idempotency_key=key,expected_subject_hash=subject_hash)))

    def offer(self,aid,*,fault=None):
        if fault not in (None,'timeout','error','unknown'): raise ValueError('지원하지 않는 Mock 장애')
        original=self.journal.get_analysis(aid)
        if original is None: return dict(status='blocked',error_code='NEG_ANALYSIS_NOT_FOUND')
        trace=original['trace']
        return self._run('mock_receive',trace,lambda:self._offer(aid,fault))

    def _offer(self,aid,fault):
        db=self.journal._connect(); committed=False
        try:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute('SELECT * FROM proposal_handoffs WHERE analysis_id=?',(aid,)).fetchone()
            if not row: raise _Rejected('NEG_HANDOFF_REQUIRED')
            stored=json.loads(row['output']); expected,review,business,digest=self.journal._final_material(db,aid,stored['handoff']['proposal_hash'])
            self.journal._validate_final_row(row,expected,review,business,digest)
            h=expected['handoff']; old=db.execute('SELECT * FROM mock_receipts WHERE handoff_id=?',(h['handoff_id'],)).fetchone()
            scope=self._mock_scope(h); prior=db.execute('SELECT handoff_id FROM mock_subjects WHERE scope_hash=?',(scope,)).fetchone()
            if prior and prior['handoff_id']!=h['handoff_id']: raise _Rejected('NEG_MOCK_CONFLICT')
            if bool(prior)!=bool(old): raise _Rejected('NEG_MOCK_CONFLICT')
            if old and (json.loads(old['payload'])!=h or old['payload_hash']!=canonical_hash('record',h)):
                raise _Rejected('NEG_MOCK_CONFLICT')
            status='duplicate' if old else ('received' if fault not in ('timeout','error') else fault)
            if not old and status=='received':
                db.execute('INSERT INTO mock_receipts VALUES(?,?,?)',(h['handoff_id'],_json(h),canonical_hash('record',h)))
                db.execute('INSERT INTO mock_subjects VALUES(?,?)',(scope,h['handoff_id']))
            db.execute('INSERT INTO mock_attempts(analysis_id,status) VALUES(?,?)',(aid,'unknown' if fault=='unknown' else status))
            db.commit(); committed=True
            return dict(status='unknown' if fault=='unknown' else status,proposal=h['handoff_id'],integration_status='mock_only',delivery_status='not_dispatched',execution_authorized=False)
        except _Rejected as error:
            db.execute('INSERT INTO mock_attempts(analysis_id,status) VALUES(?,?)',(aid,'blocked')); db.commit()
            return dict(status='blocked',error_code=str(error))
        except (sqlite3.Error,OSError,ValueError,KeyError):
            return dict(status='unknown' if committed else 'blocked',error_code='NEG_MOCK_STORAGE_FAILED')
        finally:
            if db.in_transaction: db.rollback()
            db.close()

    @staticmethod
    def _mock_scope(h):
        return canonical_hash('record',dict(domain='mock-proposal-subject',project_id=h['trace']['project_id'],response_event_id=h['trace']['response_event_id'],proposal_hash=h['proposal_hash']))

    def metrics(self):
        db=self.journal._connect()
        try: return dict(mock_calls=db.execute('SELECT count(*) FROM mock_attempts').fetchone()[0],mock_receipts=db.execute('SELECT count(*) FROM mock_receipts').fetchone()[0])
        finally: db.close()

    def traces(self,project):
        db=self.journal._connect()
        try:
            values=[]
            for row in db.execute('SELECT * FROM workflow_traces WHERE project_id=? ORDER BY rowid',(project,)):
                value=json.loads(row['payload'])
                if canonical_hash('record',value)!=row['payload_hash']: raise _Rejected('NEG_TRACE_INTEGRITY')
                values.append(value)
            return values
        finally: db.close()
