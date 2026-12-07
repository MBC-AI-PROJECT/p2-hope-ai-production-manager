"""R01~R18 및 추가 안전성. 합성 검토 fixture이며 실제 사람 승인 기록이 아니다."""
import copy
from contextlib import closing
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'src'), str(ROOT/'tools')]
from check_step02c_preflight import analysis, new_attempt, synthetic_review_fixture
from engine_fixtures import make_case
from context_fixtures import reseal
from negotiator.canonical_hash import canonical_hash
from negotiator.journal import Journal, DDL


def case(suffix='', minute=None):
    value = make_case('촬영을 3일로 늘려 주세요.')
    if suffix:
        value = new_attempt(value, suffix)
    if minute is not None:
        value[1]['captured_at'] = f'2026-12-04T00:{minute:02d}:00Z'
        reseal(value[0], value[1])
    return value


def review(value, identifier='SYNTH-REVIEW', decision='accepted', version=1):
    record, _ = synthetic_review_fixture(value, analysis(value, 'DIAG-FIXTURE'), identifier)
    record['review_version'] = version
    record['decision'] = decision
    if decision == 'pending':
        record.update(reviewer_id=None, reviewed_at=None, reason=None)
    return record


class ReviewLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec('negotiator.review_journal'), 'Review Operation 구현 필요')
        from negotiator.review_journal import ReviewJournal
        self.cls = ReviewJournal
        (ROOT/'.local').mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=ROOT/'.local')
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/'review.sqlite3'
        self.value = case()
        self.journal = self.cls(self.path, busy_timeout_ms=3000)

    def save(self, value=None, expected=None, journal=None):
        value = value or self.value
        req, bundle, run, manifest, anchor = value
        return (journal or self.journal).analyze(json.dumps(req), json.dumps(bundle), run, manifest,
            synthetic_test_anchor=anchor, source_root=ROOT/'references',
            expected_current_analysis_id=expected, attempt_id='ATT-'+req['trace']['run_id'],
            diagnostic_id='DIAG-'+req['trace']['run_id'])

    def receiver(self, *records):
        return self.cls(self.path, busy_timeout_ms=3000,
            synthetic_review_hashes=frozenset(canonical_hash('record', r) for r in records))

    def submit(self, record, key='REVIEW-KEY', expected='AN1', journal=None):
        return (journal or self.receiver(record)).submit_review(record, idempotency_key=key,
            expected_current_analysis_id=expected)

    def state(self):
        return self.journal.current_state('P1')

    def test_R01_initial_pending(self):
        self.assertEqual(self.save().status, 'committed')
        self.assertEqual(self.state().result['review_gate']['status'], 'pending')

    def test_R02_valid_first_review(self):
        self.save()
        result = self.submit(review(self.value))
        self.assertEqual(result.status, 'committed')
        self.assertEqual(result.result['review']['decision'], 'accepted')

    def test_R03_current_projection(self):
        self.save(); self.submit(review(self.value))
        state = self.state()
        self.assertEqual(state.status, 'current')
        self.assertEqual(state.result['review_gate']['status'], 'accepted_for_analysis')
        for key in ('customer_acceptance_confirmed','internal_approval_granted','execution_authorized'):
            self.assertIs(state.result['review_gate'][key], False)
        self.assertIs(state.result['execution_authorized'], False)

    def test_R04_original_immutable(self):
        self.save(); before = self.journal.get_analysis('AN1')
        self.submit(review(self.value))
        self.assertEqual(self.journal.get_analysis('AN1'), before)
        self.assertEqual(before['review_gate']['status'], 'pending')

    def test_R05_duplicate_review(self):
        self.save(); r = review(self.value)
        first = self.submit(r)
        for key in ('REVIEW-KEY','OTHER-KEY'):
            result = self.submit(r, key)
            self.assertEqual(result.status, 'duplicate')
            self.assertEqual(result.result, first.result)
        self.assertEqual(self.journal.review_count(), 1)

    def test_R06_review_identity_conflict(self):
        self.save(); r = review(self.value); self.submit(r)
        r['reason'] = '다른 내용'
        self.assertEqual(self.submit(r, 'OTHER').error_code, 'NEG_REVIEW_ID_CONFLICT')

    def test_R07_old_context_blocked(self):
        self.save(); r = review(self.value)
        self.assertEqual(self.save(case('-2',1),'AN1').status,'committed')
        self.assertEqual(self.submit(r, expected='AN1-2').error_code,'NEG_STALE_REVIEW')
        r['target_trace'] = case('-2',1)[0]['trace']
        self.assertEqual(self.submit(r, expected='AN1-2').error_code,'NEG_REVIEW_BINDING_MISMATCH')

    def test_R08_fresh_context_review(self):
        self.save(); new = case('-2',1)
        self.assertEqual(self.save(new,'AN1').status,'committed')
        self.assertEqual(self.submit(review(new,'SYNTH-NEW'), expected='AN1-2').status,'committed')
        self.assertEqual(self.state().result['analysis_id'],'AN1-2')
        self.assertEqual(self.state().result['review_gate']['status'],'accepted_for_analysis')

    def test_R09_other_project_or_analysis(self):
        self.save()
        for field in ('project_id','analysis_id','run_id','request_id','project_revision'):
            r = review(self.value)
            r['target_trace'][field] = 2 if field=='project_revision' else 'OTHER'
            self.assertEqual(self.submit(r).status,'blocked')

    def test_R10_hash_and_entire_binding(self):
        self.save()
        r = review(self.value); r['binding_hash']='f'*64
        self.assertEqual(self.submit(r).error_code,'NEG_REVIEW_BINDING_MISMATCH')
        for field in ('review_subject_hash','policy_refs','ruleset_version'):
            r = review(self.value)
            r['binding'][field] = [] if field=='policy_refs' else ('f'*64 if field=='review_subject_hash' else 'different')
            if field=='policy_refs': r['binding'][field]=[copy.deepcopy(r['binding']['evidence_refs'][0])]
            r['binding_hash']=canonical_hash('review_binding',r['binding'])
            self.assertEqual(self.submit(r).error_code,'NEG_REVIEW_BINDING_MISMATCH')

    def test_R11_concurrent_duplicates_and_conflicts(self):
        self.save(); r=review(self.value)
        def submit(_): return self.submit(r).status
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(list(pool.map(submit, range(2))),['committed','duplicate'])
        r2=copy.deepcopy(r); r2['reason']='충돌'
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda x:self.submit(x,'CONFLICT').status,[r,r2]))
        self.assertCountEqual(results,['duplicate','blocked'])
        self.assertEqual(self.journal.review_count(),1)

    def process(self, record, stage='', action='submit'):
        payload=json.dumps(record,ensure_ascii=True)
        code="import sys;sys.path.insert(0,sys.argv[1]);from test_review_lifecycle import child;child(*sys.argv[2:])"
        return subprocess.Popen([sys.executable,'-B','-c',code,str(ROOT/'tests'),str(self.path),payload,stage,action],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)

    def test_R12_process_restart(self):
        self.save(); r=review(self.value); self.submit(r)
        proc=self.process(r,action='query'); out,err=proc.communicate(timeout=20)
        self.assertEqual(proc.returncode,0,err)
        self.assertEqual(out.strip(),'accepted_for_analysis')

    def test_R13_write_failure_rollback(self):
        self.save(); r=review(self.value); journal=self.receiver(r)
        def fail(stage):
            if stage=='review_before_commit': raise sqlite3.OperationalError('합성 디스크 실패')
        journal._checkpoint=fail
        result=self.submit(r,journal=journal)
        self.assertEqual(result.error_code,'NEG_JOURNAL_WRITE_FAILED')
        self.assertEqual(self.journal.review_count(),0)
        self.assertEqual(self.state().result['review_gate']['status'],'pending')

    def test_R14_crash_after_commit_retry(self):
        self.save(); r=review(self.value)
        proc=self.process(r,'review_after_commit'); out,err=proc.communicate(timeout=20)
        self.assertEqual(proc.returncode,73,err)
        self.assertEqual(self.submit(r).status,'duplicate')
        self.assertEqual(self.journal.review_count(),1)

    def test_R15_review_never_creates_or_rewrites_handoff(self):
        from test_journal import fixture
        legacy=Journal(self.path)
        self.assertEqual(legacy.commit(*fixture(),attempt_id='legacy-att',diagnostic_id='diagnostic1').status,'committed')
        with closing(sqlite3.connect(self.path)) as db: before=db.execute('SELECT * FROM handoffs').fetchall()
        self.save(); pending=review(self.value,decision='pending'); self.submit(pending)
        accepted=review(self.value,version=2); self.submit(accepted,'NEXT')
        self.submit(accepted,'RETRY')
        with closing(sqlite3.connect(self.path)) as db: self.assertEqual(db.execute('SELECT * FROM handoffs').fetchall(),before)
        self.assertIsNone(self.state().result['analysis']['handoff'])

    def test_R16_anchor_and_approval_validation(self):
        for kind in ('missing','operational','approval'):
            value=case('-'+kind)
            if kind=='missing': value=list(value); value[4]=None
            elif kind=='operational': value[4]['approval_reference_id']='UNAPPROVED'
            else:
                value[1]['supporting_records'][1]['data']['status']='rejected'
                reseal(value[0],value[1])
            self.assertEqual(self.save(value).status,'blocked')
        self.assertEqual(self.journal.get_counts()['analyses'],0)

    def test_R17_self_issued_accepted_blocked(self):
        self.save(); r=review(self.value)
        self.assertEqual(self.submit(r,journal=self.journal).error_code,'NEG_REVIEW_SOURCE_UNTRUSTED')
        r['origin']='agent_generated'
        self.assertEqual(self.submit(r).status,'blocked')
        r=review(self.value); r['authority']='execution_approval'
        self.assertEqual(self.submit(r).status,'blocked')

    def test_R18_legacy_migration_preserves_data(self):
        from test_journal import fixture
        path=Path(self.tmp.name)/'legacy.sqlite3'
        with closing(sqlite3.connect(path)) as db: db.executescript(DDL)
        legacy=Journal(path); legacy.commit(*fixture(),attempt_id='legacy-att',diagnostic_id='diagnostic1')
        tables=('runs','events','event_aliases','analyses','idempotency','handoffs','attempts')
        with closing(sqlite3.connect(path)) as db: before={t:db.execute('SELECT * FROM '+t).fetchall() for t in tables}
        migrated=self.cls(path)
        self.assertEqual(migrated.get_analysis('analysis1'),legacy.get_analysis('analysis1'))
        self.assertEqual(migrated.current_state('project').status,'review_required')
        self.cls(path)
        with closing(sqlite3.connect(path)) as db:
            self.assertEqual({t:db.execute('SELECT * FROM '+t).fetchall() for t in tables},before)
            self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(),[])

    def test_S01_old_analysis_retry_does_not_rewind(self):
        self.save(); new=case('-2',1); self.save(new,'AN1')
        self.submit(review(new,'NEW'),expected='AN1-2')
        self.assertEqual(self.save().status,'duplicate')
        self.assertEqual(self.state().result['analysis_id'],'AN1-2')
        self.assertEqual(self.state().result['review_gate']['status'],'accepted_for_analysis')

    def test_S02_context_change_and_review_race(self):
        self.save(); r=review(self.value); journal=self.receiver(r)
        locked=threading.Event(); proceed=threading.Event()
        def hook(stage):
            if stage=='analysis_before_current':
                locked.set()
                if not proceed.wait(10): raise RuntimeError('경쟁 테스트 동기화 실패')
        journal._checkpoint=hook
        with ThreadPoolExecutor(max_workers=2) as pool:
            future=pool.submit(self.save,case('-2',1),'AN1',journal)
            self.assertTrue(locked.wait(10))
            review_future=pool.submit(self.submit,r)
            proceed.set()
            self.assertEqual(future.result(timeout=15).status,'committed')
            self.assertEqual(review_future.result(timeout=15).error_code,'NEG_STALE_REVIEW')
        self.assertEqual(self.journal.review_count(),0)

    def test_S03_review_key_conflict(self):
        self.save(); self.submit(review(self.value))
        self.assertEqual(self.submit(review(self.value,'OTHER')).error_code,'NEG_REVIEW_IDEMPOTENCY_CONFLICT')

    def test_S04_pending_next_version_and_final_policy(self):
        self.save(); pending=review(self.value,decision='pending'); self.submit(pending)
        accepted=review(self.value,version=2)
        self.assertEqual(self.submit(accepted,'NEXT').status,'committed')
        self.assertEqual(self.submit(pending,'OLD').status,'duplicate')
        self.assertEqual(self.state().result['review_gate']['status'],'accepted_for_analysis')
        rejected=review(self.value,decision='rejected',version=3)
        self.assertEqual(self.submit(rejected,'CHANGE').status,'review_required')
        self.assertEqual(self.submit(review(self.value,'NEW-ID'),'NEW-ID').status,'review_required')

    def test_S05_ambiguous_or_backward_context(self):
        self.save(); newer=case('-2',1); self.save(newer,'AN1')
        for value in (case('-3',0),case('-4',1)):
            value[1]['bundle_id']+='-different'; value[0]['context_bundle']['bundle_id']=value[1]['bundle_id']; reseal(value[0],value[1])
            self.assertEqual(self.save(value,'AN1-2').status,'review_required')
        self.assertEqual(self.state().result['analysis_id'],'AN1-2')

    def test_S06_legacy_writer_invalidates_current(self):
        self.save(); value=case('-legacy',1)
        result=Journal(self.path).commit(value[0],value[2],analysis(value,'DIAG-LEGACY'),attempt_id='ATT-LEGACY',diagnostic_id='DIAG-LEGACY')
        self.assertEqual(result.status,'committed')
        self.assertEqual(self.state().status,'review_required')
        self.assertEqual(self.submit(review(self.value)).status,'blocked')

    def test_S07_append_only_and_referential_constraints(self):
        self.save(); self.submit(review(self.value))
        with closing(self.journal._connect()) as db:
            for sql in ('DELETE FROM review_records','UPDATE review_records SET decision=\'rejected\'', 'DELETE FROM review_analysis'):
                with self.assertRaises(sqlite3.IntegrityError): db.execute(sql)

    def test_S08_actual_process_concurrency(self):
        self.save(); r=review(self.value)
        procs=[self.process(r),self.process(r)]; statuses=[]
        for proc in procs:
            out,err=proc.communicate(timeout=20); self.assertEqual(proc.returncode,0,err); statuses.append(out.strip())
        self.assertCountEqual(statuses,['committed','duplicate'])

    def test_S09_migration_failure_is_atomic(self):
        path=Path(self.tmp.name)/'migration-fail.sqlite3'
        Journal(path)
        class FailedMigration(self.cls):
            def _checkpoint(self,stage):
                if stage=='migration_before_commit': raise sqlite3.OperationalError('합성 migration 실패')
        with self.assertRaises(sqlite3.OperationalError): FailedMigration(path)
        with closing(sqlite3.connect(path)) as db:
            self.assertEqual(db.execute("SELECT name FROM sqlite_master WHERE name LIKE 'review_%'").fetchall(),[])
        self.assertEqual(self.cls(path).review_count(),0)

    def test_S10_crash_before_review_commit(self):
        self.save(); r=review(self.value)
        proc=self.process(r,'review_before_commit'); out,err=proc.communicate(timeout=20)
        self.assertEqual(proc.returncode,73,err)
        self.assertEqual(self.journal.review_count(),0)
        self.assertEqual(self.submit(r).status,'committed')

    def test_S11_pending_new_id_and_same_id_binding_conflict(self):
        self.save(); self.submit(review(self.value,decision='pending'))
        new=case('-2',1); self.save(new,'AN1')
        self.assertEqual(self.submit(review(new,version=2),'NEW',expected='AN1-2').error_code,'NEG_REVIEW_ID_CONFLICT')
        self.assertEqual(self.submit(review(new,'NEW',decision='pending'),'PENDING',expected='AN1-2').status,'committed')
        self.assertEqual(self.submit(review(new,'FINAL'),'FINAL',expected='AN1-2').status,'committed')

    def test_S12_concurrent_analysis_cas(self):
        self.save()
        values=[case('-2',1),case('-3',2)]
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda v:self.save(v,'AN1'),values))
        self.assertCountEqual([r.status for r in results],['committed','blocked'])
        self.assertEqual(self.journal.get_counts()['analyses'],2)

    def test_S13_stored_review_tamper_blocked(self):
        self.save(); self.submit(review(self.value))
        with closing(sqlite3.connect(self.path)) as db:
            db.execute('DROP TRIGGER review_records_update')
            payload=json.loads(db.execute('SELECT payload FROM review_records').fetchone()[0]); payload['reason']='변조'
            db.execute('UPDATE review_records SET payload=?',(json.dumps(payload),)); db.commit()
        self.assertEqual(self.state().status,'blocked')
        self.assertEqual(self.submit(review(self.value)).error_code,'NEG_JOURNAL_INTEGRITY')

    def test_S14_first_review_conflict_race(self):
        self.save(); first=review(self.value); other=copy.deepcopy(first); other['reason']='다른 검토'
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda r:self.submit(r),[first,other]))
        self.assertCountEqual([r.status for r in results],['committed','blocked'])
        self.assertEqual(self.journal.review_count(),1)

    def test_S15_reverse_review_then_context_race(self):
        self.save(); r=review(self.value); journal=self.receiver(r)
        locked=threading.Event(); proceed=threading.Event()
        def hook(stage):
            if stage=='review_before_commit':
                locked.set()
                if not proceed.wait(10): raise RuntimeError('경쟁 테스트 동기화 실패')
        journal._checkpoint=hook
        with ThreadPoolExecutor(max_workers=2) as pool:
            review_future=pool.submit(self.submit,r,journal=journal)
            self.assertTrue(locked.wait(10))
            context_future=pool.submit(self.save,case('-2',1),'AN1')
            proceed.set()
            self.assertEqual(review_future.result(timeout=15).status,'committed')
            self.assertEqual(context_future.result(timeout=15).status,'committed')
        self.assertEqual(self.state().result['review_gate']['status'],'pending')
        self.assertEqual(self.journal.review_count(),1)

    def test_S16_old_writer_without_extension_hook(self):
        self.save(); r=review(self.value); self.submit(r)
        # migration 이전 writer와 같은 기존 테이블 INSERT만 수행한다.
        value=case('-old-writer',1); output=analysis(value,'DIAG-OLD'); output['durability']='committed'
        from negotiator.canonical_hash import request_hash
        req=value[0]; trace=req['trace']; digest=request_hash(req)
        with closing(self.journal._connect()) as db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,?)',(trace['run_id'],trace['request_id'],trace['analysis_id'],'P1',digest,json.dumps(value[2]),'committed'))
            previous=db.execute('SELECT * FROM analyses WHERE analysis_id=?',('AN1',)).fetchone()
            db.execute('INSERT INTO analyses VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                (trace['analysis_id'],previous['event_pk'],'f'*64,digest,req['context_bundle']['bundle_hash'],
                 req['reference_manifest']['manifest_hash'],previous['response_fingerprint'],req['ruleset_version'],
                 canonical_hash('result',output),json.dumps(output),'2026-12-07T00:00:00Z'))
            db.commit()
        self.assertEqual(self.state().status,'review_required')
        self.assertEqual(self.submit(review(self.value,'LATE'),'LATE').error_code,'NEG_STALE_REVIEW')

    def test_S17_current_pointer_rewind_detected(self):
        self.save(); new=case('-2',1); self.save(new,'AN1')
        with closing(self.journal._connect()) as db:
            db.execute("UPDATE review_current SET analysis_id='AN1' WHERE project_id='P1'")
        self.assertEqual(self.state().status,'review_required')
        self.assertEqual(self.submit(review(self.value)).error_code,'NEG_STALE_REVIEW')
        self.assertEqual(self.save(case('-3',2),'AN1').status,'review_required')

    def test_S18_after_commit_exception_is_not_not_committed(self):
        self.save(); r=review(self.value); journal=self.receiver(r)
        def fail(stage):
            if stage=='review_after_commit': raise OSError('합성 응답 손실')
        journal._checkpoint=fail
        result=self.submit(r,journal=journal)
        self.assertEqual(result.error_code,'NEG_JOURNAL_ACK_UNKNOWN')
        self.assertEqual(result.result['durability'],'acknowledgement_unknown')
        self.assertEqual(self.submit(r).status,'duplicate')

    def test_S19_analysis_after_commit_exception(self):
        def fail(stage):
            if stage=='after_commit': raise OSError('합성 응답 손실')
        self.journal._checkpoint=fail
        result=self.save()
        self.assertEqual(result.error_code,'NEG_JOURNAL_ACK_UNKNOWN')
        self.assertEqual(result.result['durability'],'acknowledgement_unknown')
        self.journal._checkpoint=lambda stage:None
        self.assertEqual(self.save().status,'duplicate')

    def test_S20_schema_valid_lowercase_time(self):
        self.save(); r=review(self.value); r['reviewed_at']=r['reviewed_at'].lower()
        self.assertEqual(self.submit(r).status,'committed')

    def test_S21_submicrosecond_review_order(self):
        value=case(); value[0]['as_of']='2026-12-04T01:00:00.0000009Z'
        for item in value[1]['supporting_records']:
            if item['kind']=='response_order': item['data']['as_of']=value[0]['as_of']
        reseal(value[0],value[1])
        self.assertEqual(self.save(value).status,'committed')
        r=review(value); r['reviewed_at']='2026-12-04T01:00:00.0000001Z'
        self.assertEqual(self.submit(r).error_code,'NEG_REVIEW_TIME_INVALID')

    def test_S22_replace_cannot_overwrite_append_only(self):
        self.save(); self.submit(review(self.value))
        with closing(self.journal._connect()) as db:
            for table in ('review_records','review_analysis','review_idempotency'):
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute('INSERT OR REPLACE INTO '+table+' SELECT * FROM '+table)


def child(path,payload,stage,action):
    from negotiator.review_journal import ReviewJournal
    record=json.loads(payload)
    journal=ReviewJournal(path,busy_timeout_ms=3000,synthetic_review_hashes={canonical_hash('record',record)})
    if action=='query':
        print(journal.current_state('P1').result['review_gate']['status']); return
    if stage: journal._checkpoint=lambda point: os._exit(73) if point==stage else None
    print(journal.submit_review(record,idempotency_key='REVIEW-KEY',expected_current_analysis_id='AN1').status)


if __name__=='__main__': unittest.main()
