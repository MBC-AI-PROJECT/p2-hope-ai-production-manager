"""독립 합성 SQLite 저장소. Backend 연결/분석 생성/승인 실행 기능은 없다."""
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sqlite3

from .canonical_hash import canonical_hash, request_hash
from .schema_validation import validate, SchemaError


@dataclass(frozen=True)
class CommitResult:
    status: str
    result: dict
    error_code: str | None = None
    original_analysis_id: str | None = None


class _Rejected(Exception):
    pass


def _json(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


DDL = """
CREATE TABLE IF NOT EXISTS runs (
 run_id TEXT PRIMARY KEY NOT NULL, request_id TEXT UNIQUE NOT NULL,
 analysis_id TEXT UNIQUE NOT NULL, project_id TEXT NOT NULL,
 request_hash TEXT NOT NULL CHECK(length(request_hash)=64),
 payload TEXT NOT NULL CHECK(json_valid(payload)),
 status TEXT NOT NULL CHECK(status IN ('registered','committed','failed'))
);
CREATE TABLE IF NOT EXISTS events (
 event_pk INTEGER PRIMARY KEY, project_id TEXT NOT NULL, response_event_id TEXT NOT NULL,
 source_message_id TEXT, event_fingerprint TEXT NOT NULL CHECK(length(event_fingerprint)=64),
 first_seen_at TEXT NOT NULL, last_seen_at TEXT NOT NULL,
 UNIQUE(project_id,response_event_id), UNIQUE(project_id,source_message_id)
);
CREATE TABLE IF NOT EXISTS event_aliases (
 project_id TEXT NOT NULL, response_event_id TEXT NOT NULL, event_pk INTEGER NOT NULL REFERENCES events(event_pk),
 PRIMARY KEY(project_id,response_event_id)
);
CREATE TABLE IF NOT EXISTS analyses (
 analysis_id TEXT PRIMARY KEY NOT NULL REFERENCES runs(analysis_id),
 event_pk INTEGER NOT NULL REFERENCES events(event_pk), subject_hash TEXT NOT NULL CHECK(length(subject_hash)=64),
 request_hash TEXT NOT NULL CHECK(length(request_hash)=64), context_hash TEXT NOT NULL CHECK(length(context_hash)=64),
 manifest_hash TEXT NOT NULL CHECK(length(manifest_hash)=64), response_fingerprint TEXT NOT NULL,
 ruleset_version TEXT NOT NULL, result_hash TEXT NOT NULL CHECK(length(result_hash)=64),
 result TEXT NOT NULL CHECK(json_valid(result)), committed_at TEXT NOT NULL,
 UNIQUE(event_pk,subject_hash)
);
CREATE TABLE IF NOT EXISTS idempotency (
 project_id TEXT NOT NULL, operation TEXT NOT NULL CHECK(operation='analyze'), idempotency_key TEXT NOT NULL,
 request_hash TEXT NOT NULL CHECK(length(request_hash)=64), analysis_id TEXT NOT NULL REFERENCES analyses(analysis_id),
 created_at TEXT NOT NULL, PRIMARY KEY(project_id,operation,idempotency_key)
);
CREATE TABLE IF NOT EXISTS handoffs (
 handoff_id TEXT PRIMARY KEY NOT NULL, project_id TEXT NOT NULL, response_event_id TEXT NOT NULL,
 analysis_id TEXT UNIQUE NOT NULL REFERENCES analyses(analysis_id), business_key TEXT UNIQUE NOT NULL CHECK(length(business_key)=64),
 proposal_hash TEXT NOT NULL CHECK(length(proposal_hash)=64), payload TEXT NOT NULL CHECK(json_valid(payload)),
 created_at TEXT NOT NULL, status TEXT NOT NULL CHECK(status='not_dispatched')
);
CREATE TABLE IF NOT EXISTS attempts (
 attempt_id TEXT PRIMARY KEY NOT NULL, trace TEXT CHECK(trace IS NULL OR json_valid(trace)), diagnostic_id TEXT NOT NULL,
 started_at TEXT NOT NULL, ended_at TEXT NOT NULL, outcome TEXT NOT NULL CHECK(outcome IN ('committed','duplicate','failed')),
 error_codes TEXT NOT NULL CHECK(json_valid(error_codes)), original_analysis_id TEXT REFERENCES analyses(analysis_id)
);
"""


class Journal:
    """후보 Output을 검증하고 단일 트랜잭션으로 확정한다.

    Context 원본/TrustAnchor/ReviewBinding 진위 검증은 호출자 책임이다.
    생성자는 저장소 실패를 발생시키며 commit 실패만 BLOCKED로 변환한다.
    """
    def __init__(self, path, *, busy_timeout_ms=250):
        if isinstance(busy_timeout_ms, bool) or not isinstance(busy_timeout_ms, int) or not 1 <= busy_timeout_ms <= 10000:
            raise ValueError('busy_timeout_ms must be 1..10000')
        self.path = Path(path)
        self.busy_timeout_ms = busy_timeout_ms
        connection=self._connect()
        try:
            connection.executescript(DDL)
        finally:
            connection.close()

    def _connect(self):
        connection = sqlite3.connect(self.path, timeout=self.busy_timeout_ms/1000, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute('PRAGMA foreign_keys=ON')
        connection.execute('PRAGMA synchronous=FULL')
        connection.execute('PRAGMA busy_timeout='+str(self.busy_timeout_ms))
        return connection

    def _checkpoint(self, stage):
        """저장 수명주기 관찰 지점. 기본 구현은 부작용이 없다."""

    def _blocked(self, output, code):
        # 후보에 사용자 정의 필드가 있을 수 있으므로 정상 결과로 반환하지 않는다.
        return CommitResult('blocked', dict(outcome='BLOCKED',trace=None,handoff=None,
                          durability='not_committed',error_code=code),code)

    def _ack_unknown(self):
        return CommitResult('blocked',dict(outcome='BLOCKED',trace=None,handoff=None,
            durability='acknowledgement_unknown',execution_authorized=False,
            error_code='NEG_JOURNAL_ACK_UNKNOWN'),'NEG_JOURNAL_ACK_UNKNOWN')

    def _validate(self, request, run, output, attempt_id, diagnostic_id):
        validate('input',request)
        validate('run-context',run)
        # Candidate는 외부 Output이 아니다. 정상 Output의 committed 형태를 미리
        # 검증하되 commit 완료 전에는 이 복사본을 반환/저장하지 않는다.
        checked_output=deepcopy(output)
        if isinstance(checked_output,dict): checked_output['durability']='committed'
        validate('output',checked_output)
        for identifier in (attempt_id,diagnostic_id):
            if not isinstance(identifier,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,199}',identifier):
                raise _Rejected('NEG_INVALID_ID')
        expected={'run_id','request_id','analysis_id','project_id','mode','synthetic','created_at'}
        if set(run)!=expected or run['mode']!='offline_mock' or run['synthetic'] is not True:
            raise _Rejected('NEG_TRACE_MISMATCH')
        trace=request['trace']
        if output['diagnostic_id']!=diagnostic_id:
            raise _Rejected('NEG_TRACE_MISMATCH')
        if request['run_context_id']!=trace['run_id'] or any(run[key]!=trace[key] for key in ('run_id','request_id','analysis_id','project_id')) or output['trace']!=trace:
            raise _Rejected('NEG_TRACE_MISMATCH')
        if output['outcome']=='DUPLICATE' or output['durability']!='not_committed':
            raise _Rejected('NEG_INVALID_CANDIDATE')
        provenance=output['provenance']
        if (provenance['context_bundle_hash']!=request['context_bundle']['bundle_hash']
            or provenance['reference_manifest_hash']!=request['reference_manifest']['manifest_hash']
            or provenance['ruleset_version']!=request['ruleset_version']
            or provenance['prompt_version']!=request['prompt_version']
            or provenance['analysis_as_of']!=request['as_of']
            or any(provenance[key] is not None for key in ('original_run_id','original_request_id','original_analysis_id'))):
            raise _Rejected('NEG_PROVENANCE_MISMATCH')
        handoff=output['handoff']
        if handoff is not None:
            validate('handoff',handoff)
            self._validate_graph(handoff)
            if handoff['trace']!=trace or handoff['review_binding_hash']!=output['review_gate']['binding_hash'] or handoff['review_id']!=output['review_gate']['review_id']:
                raise _Rejected('NEG_TRACE_MISMATCH')
        if output['outcome']=='BLOCKED' and handoff is not None:
            raise _Rejected('NEG_INVALID_CANDIDATE')

    @staticmethod
    def _validate_graph(handoff):
        steps=handoff['steps']
        graph={step['step_id']:step['depends_on'] for step in steps}
        if len(graph)!=len(steps) or any(dep not in graph for deps in graph.values() for dep in deps):
            raise _Rejected('NEG_HANDOFF_GRAPH_INVALID')
        visiting=set(); visited=set()
        def visit(step):
            if step in visiting: raise _Rejected('NEG_HANDOFF_GRAPH_INVALID')
            if step in visited: return
            visiting.add(step)
            for dep in graph[step]: visit(dep)
            visiting.remove(step); visited.add(step)
        for step in graph: visit(step)

    def _stored_result(self, connection, row):
        """재생 이전 저장 JSON·Hash·SQL 실행 관계를 함께 재검증한다."""
        try:
            result=json.loads(row['result'])
            validate('output',result)
            if canonical_hash('result',result)!=row['result_hash'] or result['durability']!='committed' or result['outcome']=='DUPLICATE':
                raise ValueError('stored result hash/state mismatch')
            trace=result['trace']
            run=connection.execute('SELECT * FROM runs WHERE analysis_id=?',(row['analysis_id'],)).fetchone()
            if not run or not trace or any(trace[key]!=run[key] for key in ('project_id','run_id','request_id','analysis_id')):
                raise ValueError('stored trace relationship mismatch')
            event=connection.execute('SELECT * FROM events WHERE event_pk=?',(row['event_pk'],)).fetchone()
            alias=connection.execute('SELECT event_pk FROM event_aliases WHERE project_id=? AND response_event_id=?',(trace['project_id'],trace['response_event_id'])).fetchone()
            if not event or event['project_id']!=trace['project_id'] or not alias or alias['event_pk']!=row['event_pk'] or run['request_hash']!=row['request_hash']:
                raise ValueError('stored event relationship mismatch')
            provenance=result['provenance']
            if provenance['context_bundle_hash']!=row['context_hash'] or provenance['reference_manifest_hash']!=row['manifest_hash'] or provenance['ruleset_version']!=row['ruleset_version']:
                raise ValueError('stored provenance mismatch')
            handoff=result['handoff']
            saved_handoff=connection.execute('SELECT * FROM handoffs WHERE analysis_id=?',(row['analysis_id'],)).fetchone()
            if handoff is None:
                if saved_handoff: raise ValueError('unexpected stored handoff')
            else:
                self._validate_graph(handoff)
                if (not saved_handoff or handoff['trace']!=trace or json.loads(saved_handoff['payload'])!=handoff
                    or saved_handoff['handoff_id']!=handoff['handoff_id'] or saved_handoff['project_id']!=trace['project_id']
                    or saved_handoff['response_event_id']!=trace['response_event_id'] or saved_handoff['proposal_hash']!=handoff['proposal_hash']):
                    raise ValueError('stored handoff relationship mismatch')
            return result
        except (ValueError,TypeError,KeyError,_Rejected) as error:
            raise _Rejected('NEG_JOURNAL_INTEGRITY') from error

    def commit(self, request, run_context, output, *, attempt_id, diagnostic_id):
        """저장 실패/경쟁/무결성 실패 시 정상 Handoff를 반환하지 않는다."""
        return self._commit(request, run_context, output, attempt_id=attempt_id, diagnostic_id=diagnostic_id)

    def _commit(self, request, run_context, output, *, attempt_id, diagnostic_id,
                review_metadata=None, expected_current_analysis_id=None):
        """내부 확장 metadata도 분석과 동일 트랜잭션에 저장한다."""
        connection=None
        committed=False
        try:
            self._validate(request,run_context,output,attempt_id,diagnostic_id)
            request=deepcopy(request); output=deepcopy(output)
            trace=request['trace']; project=trace['project_id']
            req_hash=request_hash(request)
            # 동일 메일의 event 별칭을 허용하되 서로 다른 메일은 본문만으로 합치지 않는다.
            response=request['response']
            immutable={key:response[key] for key in ('kind','email_id','source_message_id','body','body_hash','received_at')}
            if response['kind']=='absence_observation':
                immutable['observation_id']=response['observation_ref']['ref_id']
            response_fingerprint=canonical_hash('record',{'domain':'response','payload':immutable})
            subject=deepcopy(request)
            subject['trace'].pop('response_event_id')
            for key in ('run_id','request_id','analysis_id'): subject['trace'].pop(key)
            for key in ('idempotency_key','run_context_id'): subject.pop(key)
            subject_hash=canonical_hash('record',{'domain':'journal-subject','payload':subject})
            now=datetime.now(timezone.utc).isoformat()
            connection=self._connect()
            connection.execute('BEGIN IMMEDIATE')
            # ID는 사업 내용이 같아도 다른 실행 조합으로 재사용할 수 없다.
            rows=connection.execute('SELECT * FROM runs WHERE run_id=? OR request_id=? OR analysis_id=?',
                   (trace['run_id'],trace['request_id'],trace['analysis_id'])).fetchall()
            for row in rows:
                if any(row[k]!=trace[k] for k in ('run_id','request_id','analysis_id','project_id')) or row['request_hash']!=req_hash:
                    raise _Rejected('NEG_ID_REUSE')
            existing_attempt=connection.execute('SELECT * FROM attempts WHERE attempt_id=?',(attempt_id,)).fetchone()
            if existing_attempt and (not rows or json.loads(existing_attempt['trace'])!=trace or existing_attempt['diagnostic_id']!=diagnostic_id):
                raise _Rejected('NEG_ATTEMPT_ID_REUSE')
            keyed=connection.execute('SELECT * FROM idempotency WHERE project_id=? AND operation=? AND idempotency_key=?',
                    (project,'analyze',request['idempotency_key'])).fetchone()
            if keyed and keyed['request_hash']!=req_hash: raise _Rejected('NEG_IDEMPOTENCY_CONFLICT')
            event=connection.execute('SELECT e.* FROM events e JOIN event_aliases a ON a.event_pk=e.event_pk WHERE a.project_id=? AND a.response_event_id=?',
                    (project,trace['response_event_id'])).fetchone()
            source=request['response']['source_message_id']
            source_event=connection.execute('SELECT * FROM events WHERE project_id=? AND source_message_id=?',(project,source)).fetchone() if source else None
            if event and source_event and event['event_pk']!=source_event['event_pk']: raise _Rejected('NEG_EVENT_CONFLICT')
            event=event or source_event
            if event and event['event_fingerprint']!=response_fingerprint: raise _Rejected('NEG_EVENT_CONFLICT')
            if event is None:
                cursor=connection.execute('INSERT INTO events(project_id,response_event_id,source_message_id,event_fingerprint,first_seen_at,last_seen_at) VALUES(?,?,?,?,?,?)',
                    (project,trace['response_event_id'],source,response_fingerprint,now,now))
                event_pk=cursor.lastrowid
            else:
                event_pk=event['event_pk']
                connection.execute('UPDATE events SET last_seen_at=? WHERE event_pk=?',(now,event_pk))
            connection.execute('INSERT OR IGNORE INTO event_aliases VALUES(?,?,?)',(project,trace['response_event_id'],event_pk))
            prior=connection.execute('SELECT * FROM analyses WHERE event_pk=? AND subject_hash=?',(event_pk,subject_hash)).fetchone()
            if keyed:
                prior=connection.execute('SELECT * FROM analyses WHERE analysis_id=?',(keyed['analysis_id'],)).fetchone()
            if not rows:
                run_record={k:run_context[k] for k in ('run_id','request_id','analysis_id','project_id','created_at','mode')}
                run_record['status']='committed'
                connection.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,?)',(trace['run_id'],trace['request_id'],trace['analysis_id'],project,req_hash,_json(run_record),'committed'))
            if prior:
                original=self._stored_result(connection,prior)
                if any(original['trace'][key]!=trace[key] for key in ('project_id','project_revision','baseline_estimate','baseline_plan')):
                    raise _Rejected('NEG_JOURNAL_INTEGRITY')
                result=deepcopy(original)
                result.update(trace=deepcopy(trace),diagnostic_id=diagnostic_id,outcome='DUPLICATE',handoff=None)
                for key in ('run_id','request_id','analysis_id'): result['provenance']['original_'+key]=original['trace'][key]
                analysis_id=prior['analysis_id']; status='duplicate'
            else:
                if connection.execute('SELECT 1 FROM analyses WHERE event_pk=?',(event_pk,)).fetchone():
                    gate=output['review_gate']
                    if gate['review_id'] is not None or gate['reuse_status']=='matched' or gate['status']=='accepted_for_analysis':
                        raise _Rejected('NEG_STALE_REVIEW')
                output['durability']='committed'
                result=output; analysis_id=trace['analysis_id']; status='committed'
                validate('output',result)
                connection.execute('INSERT INTO analyses VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                    (analysis_id,event_pk,subject_hash,req_hash,request['context_bundle']['bundle_hash'],request['reference_manifest']['manifest_hash'],
                     response_fingerprint,request['ruleset_version'],canonical_hash('result',result),_json(result),now))
                handoff=result['handoff']
                if handoff is not None:
                    business_key=canonical_hash('record',{'domain':'handoff-business','project_id':project,'event_pk':event_pk,'subject_hash':subject_hash})
                    connection.execute('INSERT INTO handoffs VALUES(?,?,?,?,?,?,?,?,?)',
                        (handoff['handoff_id'],project,trace['response_event_id'],analysis_id,business_key,handoff['proposal_hash'],_json(handoff),now,'not_dispatched'))
                if connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='review_current'").fetchone():
                    from .review_journal import record_analysis
                    self._checkpoint('analysis_before_current')
                    record_analysis(connection, request, result, review_metadata, expected_current_analysis_id)
            validate('output',result)
            if not keyed:
                connection.execute('INSERT INTO idempotency VALUES(?,?,?,?,?,?)',(project,'analyze',request['idempotency_key'],req_hash,analysis_id,now))
            if not existing_attempt:
                connection.execute('INSERT INTO attempts VALUES(?,?,?,?,?,?,?,?)',
                    (attempt_id,_json(trace),diagnostic_id,now,datetime.now(timezone.utc).isoformat(),status,'[]',analysis_id if status=='duplicate' else None))
            self._checkpoint('before_commit')
            connection.commit()
            committed=True
            self._checkpoint('after_commit')
            return CommitResult(status,result,original_analysis_id=analysis_id if status=='duplicate' else None)
        except _Rejected as error:
            return self._blocked(output,str(error))
        except SchemaError:
            return self._blocked(output,'NEG_SCHEMA_INVALID')
        except sqlite3.IntegrityError:
            return self._blocked(output,'NEG_JOURNAL_INTEGRITY')
        except (sqlite3.Error,OSError) as error:
            if committed: return self._ack_unknown()
            code='NEG_JOURNAL_BUSY' if isinstance(error,sqlite3.OperationalError) and ('locked' in str(error).lower() or 'busy' in str(error).lower()) else 'NEG_JOURNAL_WRITE_FAILED'
            return self._blocked(output,code)
        finally:
            if connection is not None:
                if connection.in_transaction: connection.rollback()
                connection.close()

    def get_counts(self):
        connection=self._connect()
        try:
            return {name:connection.execute('SELECT COUNT(*) FROM '+name).fetchone()[0]
                    for name in ('runs','events','analyses','idempotency','handoffs','attempts')}
        finally: connection.close()

    def get_analysis(self, analysis_id):
        connection=self._connect()
        try:
            row=connection.execute('SELECT * FROM analyses WHERE analysis_id=?',(analysis_id,)).fetchone()
            return self._stored_result(connection,row) if row else None
        finally: connection.close()
