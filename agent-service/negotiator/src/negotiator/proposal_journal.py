"""Proposal First 내부 저장 확장. legacy Handoff·분석·Review 기록을 변경하지 않는다."""
from copy import deepcopy
import json
import re
import sqlite3
from .journal import CommitResult, _Rejected, _json
from .review_journal import ReviewJournal, _current_verified
from .canonical_hash import canonical_hash
from .schema_validation import validate
from .proposal_builder import make_subject, validate_steps, pending_draft

DDL='''
CREATE TABLE IF NOT EXISTS proposal_migrations(version INTEGER PRIMARY KEY CHECK(version=1));
CREATE TABLE IF NOT EXISTS proposal_subjects(analysis_id TEXT PRIMARY KEY REFERENCES analyses(analysis_id),version TEXT NOT NULL,subject_hash TEXT NOT NULL CHECK(length(subject_hash)=64),payload TEXT NOT NULL CHECK(json_valid(payload)));
CREATE TABLE IF NOT EXISTS proposal_handoffs(business_key TEXT PRIMARY KEY,analysis_id TEXT UNIQUE NOT NULL REFERENCES proposal_subjects(analysis_id),review_id TEXT NOT NULL,review_version INTEGER NOT NULL,request_hash TEXT NOT NULL,output TEXT NOT NULL CHECK(json_valid(output)),output_hash TEXT NOT NULL,FOREIGN KEY(review_id,review_version) REFERENCES review_records(review_id,review_version));
CREATE TABLE IF NOT EXISTS proposal_keys(project_id TEXT NOT NULL,idempotency_key TEXT NOT NULL,request_hash TEXT NOT NULL,business_key TEXT NOT NULL REFERENCES proposal_handoffs(business_key),PRIMARY KEY(project_id,idempotency_key));
'''


def immutable(db,table,predicate):
    for op in ('UPDATE','DELETE'):
        db.execute(f"CREATE TRIGGER IF NOT EXISTS {table}_{op} BEFORE {op} ON {table} BEGIN SELECT RAISE(ABORT,'append-only'); END")
    db.execute(f"CREATE TRIGGER IF NOT EXISTS {table}_INSERT BEFORE INSERT ON {table} WHEN EXISTS(SELECT 1 FROM {table} WHERE {predicate}) BEGIN SELECT RAISE(ABORT,'append-only'); END")


class ProposalJournal(ReviewJournal):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        db=self._connect()
        try:
            db.execute('BEGIN IMMEDIATE')
            for sql in DDL.split(';'):
                if sql.strip(): db.execute(sql)
            immutable(db,'proposal_subjects','analysis_id=NEW.analysis_id')
            immutable(db,'proposal_handoffs','business_key=NEW.business_key OR analysis_id=NEW.analysis_id')
            immutable(db,'proposal_keys','project_id=NEW.project_id AND idempotency_key=NEW.idempotency_key')
            db.execute('INSERT OR IGNORE INTO proposal_migrations VALUES(1)')
            self._checkpoint('proposal_migration_before_commit'); db.commit()
        finally:
            if db.in_transaction: db.rollback()
            db.close()

    def _prepare_metadata(self,request,bundle,output):
        meta=super()._prepare_metadata(request,bundle,output)
        subject=make_subject(output); digest=canonical_hash('proposal',subject)
        meta['binding']['review_subject_hash']=digest
        meta['proposal']=dict(schema_version='negotiator.proposal-subject.v0.1',analysis_id=request['trace']['analysis_id'],
            subject=subject,subject_hash=digest,binding=deepcopy(meta['binding']))
        return meta

    def _proposal(self,db,aid,output):
        row=db.execute('SELECT * FROM proposal_subjects WHERE analysis_id=?',(aid,)).fetchone()
        if row is None: return None
        p=json.loads(row['payload'])
        if (set(p)!={'schema_version','analysis_id','subject','subject_hash','binding'}
            or p['schema_version']!='negotiator.proposal-subject.v0.1' or row['version']!=p['schema_version']
            or p['analysis_id']!=aid or p['subject']!=make_subject(output)
            or canonical_hash('proposal',p['subject'])!=p['subject_hash'] or row['subject_hash']!=p['subject_hash']
            or p['binding']['review_subject_hash']!=p['subject_hash']): raise _Rejected('NEG_PROPOSAL_INTEGRITY')
        validate('review-binding',p['binding']); validate_steps(p['subject']['handoff_steps'],output)
        meta=db.execute('SELECT binding FROM review_analysis WHERE analysis_id=?',(aid,)).fetchone()
        if meta is None or json.loads(meta['binding'])!=p['binding']: raise _Rejected('NEG_PROPOSAL_INTEGRITY')
        return p

    def _expected_subject_hash(self,db,aid,output):
        p=self._proposal(db,aid,output)
        return p['subject_hash'] if p else super()._expected_subject_hash(db,aid,output)

    def get_proposal(self,aid):
        db=self._connect()
        try:
            db.execute('BEGIN'); output,_=self._load_analysis(db,aid)
            return self._proposal(db,aid,output)
        finally:
            if db.in_transaction: db.rollback()
            db.close()

    def _final_material(self,db,aid,expected_hash,*,require_current=True):
        output,binding=self._load_analysis(db,aid); project=output['trace']['project_id']
        current=_current_verified(db,project)
        if require_current and (not current or current['analysis_id']!=aid): raise _Rejected('NEG_STALE_HANDOFF')
        p=self._proposal(db,aid,output)
        if not p: raise _Rejected('NEG_PROPOSAL_REANALYSIS_REQUIRED')
        if p['subject_hash']!=expected_hash: raise _Rejected('NEG_PROPOSAL_HASH_MISMATCH')
        row=db.execute('SELECT * FROM review_records WHERE analysis_id=? ORDER BY sequence DESC LIMIT 1',(aid,)).fetchone()
        if not row: raise _Rejected('NEG_REVIEW_REQUIRED')
        receipt=self._stored_review(db,row); review=receipt['review']
        if review['decision']!='accepted' or not p['subject']['handoff_steps']: raise _Rejected('NEG_REVIEW_REQUIRED')
        if any(i['severity']=='blocking' for i in output['issues']): raise _Rejected('NEG_BLOCKED_HANDOFF')
        analysis=db.execute('SELECT * FROM analyses WHERE analysis_id=?',(aid,)).fetchone()
        business=canonical_hash('record',dict(domain='handoff-business',project_id=project,event_pk=analysis['event_pk'],subject_hash=analysis['subject_hash']))
        digest=canonical_hash('record',dict(analysis_id=aid,subject_hash=expected_hash,binding_hash=review['binding_hash'],review_id=review['review_id'],review_version=review['review_version']))
        output=deepcopy(output)
        output['review_gate'].update(status='accepted_for_analysis',binding_hash=review['binding_hash'],review_id=review['review_id'],reuse_status='matched')
        h=dict(schema_version='negotiator.pm-handoff.v0.2',handoff_id='HO-'+business,trace=deepcopy(output['trace']),
            proposal_hash=p['subject_hash'],review_binding_hash=review['binding_hash'],review_id=review['review_id'],
            intent='proposal',execution_authorized=False,delivery_status='not_dispatched',integration_status='mock_only',
            human_review_required=True,steps=deepcopy(p['subject']['handoff_steps']),source_refs=deepcopy(output['provenance']['source_refs']),
            blocking_issue_codes=deepcopy(output['review_gate']['blocking_issue_codes']))
        output['handoff']=h; validate('handoff',h); validate('output',output)
        return output,review,business,digest

    @staticmethod
    def _validate_final_row(row,output,review,business,digest):
        if (row['analysis_id']!=output['trace']['analysis_id'] or row['business_key']!=business
            or row['review_id']!=review['review_id'] or row['review_version']!=review['review_version']
            or row['request_hash']!=digest or row['output_hash']!=canonical_hash('result',output)
            or json.loads(row['output'])!=output): raise _Rejected('NEG_HANDOFF_CONFLICT')

    def finalize_handoff(self,analysis_id,*,idempotency_key,expected_subject_hash):
        db=None; committed=False
        try:
            if not isinstance(idempotency_key,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,199}',idempotency_key): raise _Rejected('NEG_INVALID_ID')
            db=self._connect(); db.execute('BEGIN IMMEDIATE')
            base,_=self._load_analysis(db,analysis_id); project=base['trace']['project_id']
            keyed=db.execute('SELECT * FROM proposal_keys WHERE project_id=? AND idempotency_key=?',(project,idempotency_key)).fetchone()
            if keyed:
                old=db.execute('SELECT * FROM proposal_handoffs WHERE business_key=?',(keyed['business_key'],)).fetchone()
                if old is None or old['analysis_id']!=analysis_id or json.loads(old['output'])['handoff']['proposal_hash']!=expected_subject_hash:
                    raise _Rejected('NEG_HANDOFF_IDEMPOTENCY_CONFLICT')
            output,review,business,digest=self._final_material(db,analysis_id,expected_subject_hash)
            if keyed and (keyed['request_hash']!=digest or keyed['business_key']!=business): raise _Rejected('NEG_HANDOFF_IDEMPOTENCY_CONFLICT')
            old=db.execute('SELECT * FROM proposal_handoffs WHERE business_key=?',(business,)).fetchone()
            if old:
                self._validate_final_row(old,output,review,business,digest)
                status='duplicate'
            else:
                # business_key를 변경하지 않고 동일 프로젝트·응답 업무·Subject의 재확정을 방지한다.
                existing=db.execute("SELECT h.business_key FROM proposal_handoffs h JOIN analyses a ON a.analysis_id=h.analysis_id JOIN runs r ON r.analysis_id=a.analysis_id WHERE r.project_id=? AND a.event_pk=(SELECT event_pk FROM analyses WHERE analysis_id=?) AND json_extract(h.output,'$.handoff.proposal_hash')=?",(project,analysis_id,expected_subject_hash)).fetchone()
                if existing: raise _Rejected('NEG_HANDOFF_CONFLICT')
                db.execute('INSERT INTO proposal_handoffs VALUES(?,?,?,?,?,?,?)',(business,analysis_id,review['review_id'],review['review_version'],digest,_json(output),canonical_hash('result',output)))
                status='committed'
            if not keyed: db.execute('INSERT INTO proposal_keys VALUES(?,?,?,?)',(project,idempotency_key,digest,business))
            self._checkpoint('handoff_before_commit'); db.commit(); committed=True; self._checkpoint('handoff_after_commit')
            return CommitResult(status,output)
        except _Rejected as error: return self._blocked({},str(error))
        except (ValueError,TypeError,KeyError): return self._blocked({},'NEG_PROPOSAL_INTEGRITY')
        except (sqlite3.Error,OSError): return self._ack_unknown() if committed else self._blocked({},'NEG_JOURNAL_WRITE_FAILED')
        finally:
            if db is not None:
                if db.in_transaction: db.rollback()
                db.close()

    def workflow_state(self,project):
        db=self._connect()
        try:
            db.execute('BEGIN'); current=_current_verified(db,project)
            if not current: return self._required('NEG_CURRENT_STATE_UNVERIFIED')
            aid=current['analysis_id']; output,binding=self._load_analysis(db,aid); p=self._proposal(db,aid,output)
            latest=db.execute('SELECT * FROM review_records WHERE analysis_id=? ORDER BY sequence DESC LIMIT 1',(aid,)).fetchone()
            receipt=self._stored_review(db,latest) if latest else None
            state='pending' if not receipt else receipt['review']['decision']
            final=db.execute('SELECT * FROM proposal_handoffs WHERE analysis_id=?',(aid,)).fetchone(); handoff=None
            if final:
                expected,review,business,digest=self._final_material(db,aid,p['subject_hash'])
                self._validate_final_row(final,expected,review,business,digest)
                handoff=expected['handoff']
            return CommitResult('current',dict(analysis_id=aid,analysis=output,proposal=p,review_receipt=receipt,
                gate_status={'accepted':'accepted_for_analysis','rejected':'rejected','pending':'pending'}[state],
                handoff=handoff,draft_steps=pending_draft(output) if state=='pending' else [],execution_authorized=False))
        except (_Rejected,ValueError,TypeError,KeyError,sqlite3.Error): return self._blocked({},'NEG_JOURNAL_INTEGRITY')
        finally:
            if db.in_transaction: db.rollback()
            db.close()

    def handoff_history(self,project):
        db=self._connect()
        try:
            db.execute('BEGIN')
            rows=db.execute('SELECT h.* FROM proposal_handoffs h JOIN runs r ON r.analysis_id=h.analysis_id WHERE r.project_id=?',(project,)).fetchall()
            history=[]
            for row in rows:
                payload=json.loads(row['output'])
                output,review,business,digest=self._final_material(db,row['analysis_id'],payload['handoff']['proposal_hash'],require_current=False)
                self._validate_final_row(row,output,review,business,digest)
                history.append(dict(historical=True,current_validity='not_asserted',output=output))
            return history
        finally: db.close()
