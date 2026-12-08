"""STEP02-C.1 합성 Review 저장 계약. 운영 승인·외부 실행 API가 아니다."""
from copy import deepcopy
from datetime import datetime, timezone
from decimal import Decimal
import json
import re
import sqlite3

from .canonical_hash import canonical_hash, strict_loads, CONTEXT_MAX_BYTES
from .context_validator import review_matches
from .journal import Journal, CommitResult, _Rejected, _json
from .negotiation_engine import analyze_offline
from .review_binding import build_binding, subject_hash
from .schema_validation import validate, SchemaError


REVIEW_DDL = """
CREATE TABLE IF NOT EXISTS review_migrations(version INTEGER PRIMARY KEY CHECK(version=1));
CREATE TABLE IF NOT EXISTS review_analysis(
 analysis_id TEXT PRIMARY KEY REFERENCES analyses(analysis_id),
 binding TEXT NOT NULL CHECK(json_valid(binding)), binding_hash TEXT NOT NULL CHECK(length(binding_hash)=64),
 captured_at TEXT NOT NULL, as_of TEXT NOT NULL, revision INTEGER NOT NULL CHECK(revision>0),
 metadata_hash TEXT NOT NULL CHECK(length(metadata_hash)=64)
);
CREATE TABLE IF NOT EXISTS review_current(
 project_id TEXT PRIMARY KEY, analysis_id TEXT NOT NULL REFERENCES analyses(analysis_id),
 valid INTEGER NOT NULL CHECK(valid IN (0,1))
);
CREATE TABLE IF NOT EXISTS review_analysis_order(
 sequence INTEGER PRIMARY KEY AUTOINCREMENT, analysis_id TEXT NOT NULL UNIQUE REFERENCES analyses(analysis_id)
);
CREATE TABLE IF NOT EXISTS review_records(
 sequence INTEGER PRIMARY KEY, review_id TEXT NOT NULL, review_version INTEGER NOT NULL CHECK(review_version>0),
 analysis_id TEXT NOT NULL REFERENCES review_analysis(analysis_id), project_id TEXT NOT NULL,
 binding_hash TEXT NOT NULL CHECK(length(binding_hash)=64), decision TEXT NOT NULL CHECK(decision IN ('pending','accepted','rejected')),
 record_hash TEXT NOT NULL CHECK(length(record_hash)=64), payload TEXT NOT NULL CHECK(json_valid(payload)),
 receipt TEXT NOT NULL CHECK(json_valid(receipt)), receipt_hash TEXT NOT NULL CHECK(length(receipt_hash)=64),
 UNIQUE(review_id,review_version)
);
CREATE TABLE IF NOT EXISTS review_idempotency(
 project_id TEXT NOT NULL, idempotency_key TEXT NOT NULL, record_hash TEXT NOT NULL CHECK(length(record_hash)=64),
 review_id TEXT NOT NULL, review_version INTEGER NOT NULL,
 PRIMARY KEY(project_id,idempotency_key),
 FOREIGN KEY(review_id,review_version) REFERENCES review_records(review_id,review_version)
);
"""


def _time(value):
    # RFC3339의 허용 소수 자릿수를 microsecond로 절삭하지 않는다.
    value=value.upper()
    match=re.fullmatch(r'(.*T\d{2}:\d{2}:\d{2})(\.\d+)?(Z|[+-]\d{2}:\d{2})',value)
    if match is None: raise ValueError('RFC3339 시각 필요')
    whole=datetime.fromisoformat((match[1]+match[3]).replace('Z','+00:00'))
    return whole,Decimal(match[2] or '0')


def _latest_analysis(db,project,exclude=None):
    row=db.execute('SELECT o.analysis_id FROM review_analysis_order o JOIN runs r ON r.analysis_id=o.analysis_id '
                   'WHERE r.project_id=? AND (? IS NULL OR o.analysis_id<>?) ORDER BY o.sequence DESC LIMIT 1',
                   (project,exclude,exclude)).fetchone()
    return row['analysis_id'] if row else None


def _current_verified(db,project):
    current=db.execute('SELECT * FROM review_current WHERE project_id=?',(project,)).fetchone()
    if not current or not current['valid'] or current['analysis_id']!=_latest_analysis(db,project):
        return None
    return current


def _metadata_hash(metadata):
    return canonical_hash('record', {'domain':'review-analysis-v1', **metadata})


def record_analysis(db, request, output, metadata, expected):
    """호출자는 분석 저장 트랜잭션을 보유한다. legacy writer는 현재성만 무효화한다."""
    trace=request['trace']; project=trace['project_id']; aid=trace['analysis_id']
    current=db.execute('SELECT * FROM review_current WHERE project_id=?',(project,)).fetchone()
    if metadata is None:
        db.execute('INSERT INTO review_current VALUES(?,?,0) ON CONFLICT(project_id) DO UPDATE SET analysis_id=excluded.analysis_id,valid=0',(project,aid))
        return
    metadata=deepcopy(metadata)
    proposal=metadata.pop('proposal',None)
    if (current['analysis_id'] if current else None)!=_latest_analysis(db,project,exclude=aid):
        raise _Rejected('NEG_CURRENT_STATE_UNVERIFIED')
    if (current['analysis_id'] if current else None)!=expected or (current and not current['valid']):
        raise _Rejected('NEG_CURRENT_ANALYSIS_CONFLICT')
    if not current and db.execute('SELECT 1 FROM analyses a JOIN runs r ON r.analysis_id=a.analysis_id WHERE r.project_id=? AND a.analysis_id<>?',(project,aid)).fetchone():
        raise _Rejected('NEG_CURRENT_STATE_UNVERIFIED')
    if current:
        old=db.execute('SELECT * FROM review_analysis WHERE analysis_id=?',(current['analysis_id'],)).fetchone()
        if old is None: raise _Rejected('NEG_CURRENT_STATE_UNVERIFIED')
        old_binding=json.loads(old['binding'])
        old_metadata=dict(binding=old_binding,captured_at=old['captured_at'],as_of=old['as_of'],revision=old['revision'])
        if _metadata_hash(old_metadata)!=old['metadata_hash'] or canonical_hash('review_binding',old_binding)!=old['binding_hash']:
            raise _Rejected('NEG_JOURNAL_INTEGRITY')
        changed=metadata['binding']['context_bundle']!=old_binding['context_bundle']
        if (metadata['revision']<old['revision'] or _time(metadata['as_of'])<_time(old['as_of'])
            or _time(metadata['captured_at'])<_time(old['captured_at'])
            or (changed and _time(metadata['captured_at'])<=_time(old['captured_at']))):
            raise _Rejected('NEG_CURRENT_STATE_UNVERIFIED')
    db.execute('INSERT INTO review_analysis VALUES(?,?,?,?,?,?,?)',
        (aid,_json(metadata['binding']),canonical_hash('review_binding',metadata['binding']),
         metadata['captured_at'],metadata['as_of'],metadata['revision'],_metadata_hash(metadata)))
    db.execute('INSERT INTO review_current VALUES(?,?,1) ON CONFLICT(project_id) DO UPDATE SET analysis_id=excluded.analysis_id,valid=1',(project,aid))
    if proposal is not None:
        db.execute('INSERT INTO proposal_subjects VALUES(?,?,?,?)',
            (aid,proposal['schema_version'],proposal['subject_hash'],_json(proposal)))


class ReviewJournal(Journal):
    """신뢰 설정을 고객 입력에서 가져오지 않는 합성 전용 저장소."""
    def __init__(self,path,*,busy_timeout_ms=250,synthetic_review_hashes=()):
        self._review_hashes=frozenset(synthetic_review_hashes)
        if any(not isinstance(h,str) or not re.fullmatch('[a-f0-9]{64}',h) for h in self._review_hashes):
            raise ValueError('합성 Review hash 설정 오류')
        super().__init__(path,busy_timeout_ms=busy_timeout_ms)
        db=self._connect()
        try:
            # executescript의 자동 COMMIT을 피하고 DDL도 동일 transaction으로 처리한다.
            db.execute('BEGIN IMMEDIATE')
            for statement in REVIEW_DDL.split(';'):
                if statement.strip(): db.execute(statement)
            # SQL trigger로 구버전 Python writer의 신규 분석도 관찰한다.
            db.execute('INSERT INTO review_analysis_order(analysis_id) SELECT a.analysis_id FROM analyses a '
                       'WHERE NOT EXISTS(SELECT 1 FROM review_analysis_order o WHERE o.analysis_id=a.analysis_id) ORDER BY a.rowid')
            db.execute('CREATE TRIGGER IF NOT EXISTS review_observe_analysis AFTER INSERT ON analyses '
                       'BEGIN INSERT INTO review_analysis_order(analysis_id) VALUES(NEW.analysis_id); END')
            for table in ('review_analysis','review_records','review_idempotency','review_analysis_order'):
                for operation in ('UPDATE','DELETE'):
                    db.execute(f"CREATE TRIGGER IF NOT EXISTS {table}_{operation.lower()} BEFORE {operation} ON {table} BEGIN SELECT RAISE(ABORT,'append-only'); END")
            conflicts={
                'review_analysis':'analysis_id=NEW.analysis_id',
                'review_records':'(review_id=NEW.review_id AND review_version=NEW.review_version) OR sequence=NEW.sequence',
                'review_idempotency':'project_id=NEW.project_id AND idempotency_key=NEW.idempotency_key',
                'review_analysis_order':'analysis_id=NEW.analysis_id OR sequence=NEW.sequence',
            }
            for table,predicate in conflicts.items():
                db.execute(f"CREATE TRIGGER IF NOT EXISTS {table}_insert BEFORE INSERT ON {table} WHEN EXISTS(SELECT 1 FROM {table} WHERE {predicate}) BEGIN SELECT RAISE(ABORT,'append-only identity conflict'); END")
            db.execute('INSERT OR IGNORE INTO review_migrations VALUES(1)')
            self._checkpoint('migration_before_commit')
            db.commit()
        finally:
            if db.in_transaction: db.rollback()
            db.close()

    def analyze(self,request_json,context_json,run_context,manifest,*,synthetic_test_anchor,
                source_root,expected_current_analysis_id,attempt_id,diagnostic_id):
        """검증된 합성 분석만 현재 상태 대상으로 등록한다. Review 입력은 받지 않는다."""
        run_context=deepcopy(run_context); manifest=deepcopy(manifest); anchor=deepcopy(synthetic_test_anchor)
        output=analyze_offline(request_json,context_json,run_context,manifest,
            synthetic_test_anchor=anchor,source_root=source_root,diagnostic_id=diagnostic_id)
        if output['review_gate']['status']!='pending' or output['classification'] is None or output['outcome']=='BLOCKED':
            rejected=self._blocked(output,'NEG_ANALYSIS_NOT_REVIEWABLE')
            rejected.result['validation_codes']=[issue['code'] for issue in output['issues']]
            return rejected
        try:
            request=strict_loads(request_json)
            bundle=strict_loads(context_json,max_bytes=CONTEXT_MAX_BYTES)
            metadata=self._prepare_metadata(request,bundle,output)
            result=self._commit(request,run_context,output,attempt_id=attempt_id,diagnostic_id=diagnostic_id,
                review_metadata=metadata,expected_current_analysis_id=expected_current_analysis_id)
            if result.error_code=='NEG_CURRENT_STATE_UNVERIFIED': return self._required(result.error_code)
            return result
        except (ValueError,TypeError,KeyError):
            return self._blocked(output,'NEG_SCHEMA_INVALID')

    def _required(self,code):
        return CommitResult('review_required',dict(outcome='REVIEW_REQUIRED',error_code=code,
            execution_authorized=False,handoff=None),code)

    def _prepare_metadata(self,request,bundle,output):
        return dict(binding=build_binding(request,bundle,output),captured_at=bundle['captured_at'],
                    as_of=request['as_of'],revision=request['trace']['project_revision'])

    def _expected_subject_hash(self,db,aid,output):
        return subject_hash(output)

    def _load_analysis(self,db,aid):
        row=db.execute('SELECT * FROM analyses WHERE analysis_id=?',(aid,)).fetchone()
        meta=db.execute('SELECT * FROM review_analysis WHERE analysis_id=?',(aid,)).fetchone()
        if row is None or meta is None: raise _Rejected('NEG_ANALYSIS_NOT_REVIEWABLE')
        output=self._stored_result(db,row)
        binding=json.loads(meta['binding']); validate('review-binding',binding)
        metadata=dict(binding=binding,captured_at=meta['captured_at'],as_of=meta['as_of'],revision=meta['revision'])
        trace=output['trace']
        if (canonical_hash('review_binding',binding)!=meta['binding_hash'] or _metadata_hash(metadata)!=meta['metadata_hash']
            or binding['review_subject_hash']!=self._expected_subject_hash(db,aid,output)
            or binding['context_bundle']['bundle_hash']!=row['context_hash']
            or binding['reference_manifest']['manifest_hash']!=row['manifest_hash']
            or any(binding[b]!=trace[t] for b,t in (('project_id','project_id'),('project_revision','project_revision'),
                ('response_event_id','response_event_id'),('latest_estimate','baseline_estimate'),('latest_plan','baseline_plan')))
            or output['review_gate']['status']!='pending' or output['handoff'] is not None):
            raise _Rejected('NEG_JOURNAL_INTEGRITY')
        return output,binding

    def _stored_review(self,db,row):
        record=json.loads(row['payload']); receipt=json.loads(row['receipt'])
        validate('review',record)
        output,binding=self._load_analysis(db,row['analysis_id'])
        if (canonical_hash('record',record)!=row['record_hash'] or canonical_hash('record',receipt)!=row['receipt_hash']
            or record['target_trace']!=output['trace'] or record['binding']!=binding
            or record['binding_hash']!=canonical_hash('review_binding',binding)
            or any(record[k]!=row[k] for k in ('review_id','review_version','decision','binding_hash'))
            or row['project_id']!=output['trace']['project_id'] or receipt.get('review')!=record
            or receipt.get('record_hash')!=row['record_hash'] or receipt.get('analysis_id')!=row['analysis_id']
            or receipt.get('execution_authorized') is not False):
            raise _Rejected('NEG_JOURNAL_INTEGRITY')
        return receipt

    def submit_review(self,record,*,idempotency_key,expected_current_analysis_id):
        """외부 합성 fixture를 저장한다. 승인 record 생성 및 재분석을 하지 않는다."""
        db=None
        committed=False
        try:
            record=deepcopy(record); validate('review',record)
            if not isinstance(idempotency_key,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,199}',idempotency_key):
                raise _Rejected('NEG_INVALID_ID')
            digest=canonical_hash('record',record)
            if digest not in self._review_hashes: raise _Rejected('NEG_REVIEW_SOURCE_UNTRUSTED')
            trace=record['target_trace']; project=trace['project_id']; aid=trace['analysis_id']
            db=self._connect(); db.execute('BEGIN IMMEDIATE')
            keyed=db.execute('SELECT * FROM review_idempotency WHERE project_id=? AND idempotency_key=?',(project,idempotency_key)).fetchone()
            if keyed and keyed['record_hash']!=digest: raise _Rejected('NEG_REVIEW_IDEMPOTENCY_CONFLICT')
            prior=db.execute('SELECT * FROM review_records WHERE review_id=? AND review_version=?',(record['review_id'],record['review_version'])).fetchone()
            if prior and prior['record_hash']!=digest: raise _Rejected('NEG_REVIEW_ID_CONFLICT')
            if keyed and (not prior or keyed['review_id']!=prior['review_id'] or keyed['review_version']!=prior['review_version']):
                raise _Rejected('NEG_JOURNAL_INTEGRITY')
            if prior:
                receipt=self._stored_review(db,prior); status='duplicate'
            else:
                output,binding=self._load_analysis(db,aid)
                current=_current_verified(db,project)
                if not current or not current['valid'] or current['analysis_id']!=aid or aid!=expected_current_analysis_id:
                    raise _Rejected('NEG_STALE_REVIEW')
                if trace!=output['trace']: raise _Rejected('NEG_REVIEW_TARGET_MISMATCH')
                if (record['binding']!=binding or record['binding_hash']!=canonical_hash('review_binding',binding)
                    or (record['decision']=='accepted' and not review_matches(record,binding))):
                    raise _Rejected('NEG_REVIEW_BINDING_MISMATCH')
                if record['reviewed_at'] is not None and _time(record['reviewed_at'])<_time(output['provenance']['analysis_as_of']):
                    raise _Rejected('NEG_REVIEW_TIME_INVALID')
                identity=db.execute('SELECT * FROM review_records WHERE review_id=? ORDER BY review_version DESC LIMIT 1',(record['review_id'],)).fetchone()
                if identity:
                    self._stored_review(db,identity)
                    if identity['analysis_id']!=aid or identity['binding_hash']!=record['binding_hash']:
                        raise _Rejected('NEG_REVIEW_ID_CONFLICT')
                latest=db.execute('SELECT * FROM review_records WHERE analysis_id=? ORDER BY sequence DESC LIMIT 1',(aid,)).fetchone()
                if latest:
                    self._stored_review(db,latest)
                    if latest['decision']!='pending': return self._required('NEG_REVIEW_FINAL_CHANGE_REQUIRES_POLICY')
                if record['review_version']!=(identity['review_version']+1 if identity else 1):
                    raise _Rejected('NEG_REVIEW_VERSION_CONFLICT')
                receipt=dict(schema_version='negotiator.review-receipt.v0.1',analysis_id=aid,
                    review=record,record_hash=digest,durability='committed',execution_authorized=False,
                    origin='synthetic_offline_journal')
                db.execute('INSERT INTO review_records(review_id,review_version,analysis_id,project_id,binding_hash,decision,record_hash,payload,receipt,receipt_hash) VALUES(?,?,?,?,?,?,?,?,?,?)',
                    (record['review_id'],record['review_version'],aid,project,record['binding_hash'],record['decision'],digest,_json(record),_json(receipt),canonical_hash('record',receipt)))
                status='committed'
            if not keyed:
                db.execute('INSERT INTO review_idempotency VALUES(?,?,?,?,?)',(project,idempotency_key,digest,record['review_id'],record['review_version']))
            self._checkpoint('review_before_commit'); db.commit(); committed=True; self._checkpoint('review_after_commit')
            return CommitResult(status,receipt)
        except _Rejected as error: return self._blocked({},str(error))
        except SchemaError: return self._blocked({},'NEG_SCHEMA_INVALID')
        except sqlite3.IntegrityError: return self._blocked({},'NEG_JOURNAL_INTEGRITY')
        except (sqlite3.Error,OSError) as error:
            if committed: return self._ack_unknown()
            code='NEG_JOURNAL_BUSY' if 'locked' in str(error).lower() or 'busy' in str(error).lower() else 'NEG_JOURNAL_WRITE_FAILED'
            return self._blocked({},code)
        except (ValueError,KeyError,TypeError): return self._blocked({},'NEG_JOURNAL_INTEGRITY')
        finally:
            if db is not None:
                if db.in_transaction: db.rollback()
                db.close()

    def current_state(self,project_id):
        """단일 read snapshot에서 현재 분석과 Review를 결합한다. 원본 Output은 불변이다."""
        db=self._connect()
        try:
            db.execute('BEGIN')
            current=_current_verified(db,project_id)
            if not current or not current['valid']: return self._required('NEG_CURRENT_STATE_UNVERIFIED')
            output,binding=self._load_analysis(db,current['analysis_id'])
            if output['trace']['project_id']!=project_id: raise _Rejected('NEG_JOURNAL_INTEGRITY')
            row=db.execute('SELECT * FROM review_records WHERE analysis_id=? ORDER BY sequence DESC LIMIT 1',(current['analysis_id'],)).fetchone()
            receipt=self._stored_review(db,row) if row else None
            gate=deepcopy(output['review_gate'])
            if receipt:
                record=receipt['review']
                gate.update(status={'pending':'pending','accepted':'accepted_for_analysis','rejected':'rejected'}[record['decision']],
                    review_id=record['review_id'],binding_hash=record['binding_hash'],
                    reuse_status='matched' if record['decision']=='accepted' else 'not_applicable')
            return CommitResult('current',dict(schema_version='negotiator.current-state.v0.1',
                project_id=project_id,analysis_id=current['analysis_id'],analysis=output,review_receipt=receipt,
                review_gate=gate,execution_authorized=False,currentness='local_synthetic_snapshot_only'))
        except (_Rejected,ValueError,KeyError,TypeError,sqlite3.Error):
            return self._blocked({},'NEG_JOURNAL_INTEGRITY')
        finally:
            if db.in_transaction: db.rollback()
            db.close()

    def review_count(self):
        db=self._connect()
        try: return db.execute('SELECT COUNT(*) FROM review_records').fetchone()[0]
        finally: db.close()
