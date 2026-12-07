"""합성 Journal 저장 후보만 시험한다. 협상 생성/실제 승인 테스트가 아니다."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))


def fixture(suffix='1'):
    from negotiator.canonical_hash import body_hash
    trace = dict(project_id='project', run_id='run'+suffix, request_id='request'+suffix,
                 analysis_id='analysis'+suffix, response_event_id='event', project_revision=1,
                 baseline_estimate=dict(document_version_id='doc',target_id='estimate',target_version=1,content_hash='a'*64),baseline_plan=None)
    request = dict(schema_version='negotiator.input.v0.2',trace=trace,mode='offline_mock',synthetic=True,
                   idempotency_key='key'+suffix,run_context_id='run'+suffix,
                   response=dict(kind='message',email_id='email',source_message_id='message',body='합성 질문',
                                 body_hash=body_hash('합성 질문'),received_at='2026-12-04T00:00:00Z',observation_ref=None,
                                 reply_evidence_ref=None,referenced_estimate=copy.deepcopy(trace['baseline_estimate'])),
                   requested_changes=[],context_bundle=dict(bundle_id='bundle',bundle_hash='b'*64),
                   reference_manifest=dict(manifest_id='manifest',manifest_hash='c'*64,trust_anchor_id='anchor'),
                   ruleset_version='negotiator.rules.v0.2',prompt_version='negotiator.system.v0.2',as_of='2026-12-04T00:00:00Z')
    run = {k:trace[k] for k in ('run_id','request_id','analysis_id','project_id')}
    run.update(mode='offline_mock',synthetic=True,created_at=request['as_of'])
    handoff = dict(schema_version='negotiator.pm-handoff.v0.2',handoff_id='handoff'+suffix,trace=copy.deepcopy(trace),
                   proposal_hash='d'*64,review_binding_hash='e'*64,review_id=None,intent='proposal',execution_authorized=False,
                   delivery_status='not_dispatched',integration_status='mock_only',human_review_required=True,
                   steps=[dict(step_id='step',action='CLARIFY_CUSTOMER',suggested_owner='HUMAN',depends_on=[],change_ids=[],reason='합성 저장 시험',prerequisites=[])],
                   source_refs=[],blocking_issue_codes=[])
    output = dict(schema_version='negotiator.output.v0.2',trace=copy.deepcopy(trace),diagnostic_id='diagnostic'+suffix,
                  mode='offline_mock',backend_adapter='mock',model_used=False,execution_authorized=False,outcome='REVIEW_REQUIRED',
                  classification=None,change_assessments=[],impacts=[],strategies=[],questions=['합성 질문'],
                  review_gate=dict(required=True,status='pending',binding_hash='e'*64,review_id=None,reuse_status='not_applicable',
                                   review_items=[],blocking_issue_codes=[],customer_acceptance_confirmed=False,internal_approval_granted=False,execution_authorized=False),
                  handoff=handoff,issues=[],provenance=dict(ruleset_version=request['ruleset_version'],prompt_version=request['prompt_version'],adapter_version='mock.v0.2',
                  context_bundle_hash='b'*64,reference_manifest_hash='c'*64,analysis_as_of=request['as_of'],original_run_id=None,original_request_id=None,original_analysis_id=None,source_refs=[]),durability='not_committed')
    return request,run,output


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec('negotiator.journal'), 'Journal implementation required')
        from negotiator.journal import Journal
        self.Journal=Journal
        (ROOT/'.local').mkdir(exist_ok=True)
        self.tmp=tempfile.TemporaryDirectory(dir=ROOT/'.local')
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'journal.sqlite3'
        self.journal=Journal(self.path,busy_timeout_ms=100)

    def commit(self, suffix='1', mutate=None):
        req,run,out=fixture(suffix)
        if mutate: mutate(req,run,out)
        return self.journal.commit(req,run,out,attempt_id='attempt'+suffix,diagnostic_id='diagnostic'+suffix)

    def test_commit_restart_and_duplicate_provenance(self):
        first=self.commit()
        self.assertEqual(first.status,'committed')
        self.assertEqual(first.result['durability'],'committed')
        self.journal=self.Journal(self.path)
        second=self.commit('2')
        self.assertEqual(second.status,'duplicate')
        self.assertEqual(second.result['trace']['analysis_id'],'analysis2')
        self.assertEqual(second.result['provenance']['original_analysis_id'],'analysis1')
        self.assertIsNone(second.result['handoff'])
        self.assertEqual(self.journal.get_counts()['analyses'],1)
        self.assertEqual(self.journal.get_counts()['handoffs'],1)

    def test_same_key_changed_body_conflict(self):
        self.commit()
        def change(req,run,out):
            req['idempotency_key']='key1'; req['as_of']='2026-12-05T00:00:00Z'
            out['provenance']['analysis_as_of']=req['as_of']
        result=self.commit('2',change)
        self.assertEqual(result.error_code,'NEG_IDEMPOTENCY_CONFLICT')
        self.assertIsNone(result.result['handoff'])

    def test_same_key_same_business_new_attempt_is_duplicate(self):
        self.commit()
        def change(req,run,out): req['idempotency_key']='key1'
        self.assertEqual(self.commit('2',change).status,'duplicate')

    def test_exact_retry_recovers_committed_result(self):
        self.assertEqual(self.commit().status,'committed')
        self.assertEqual(self.commit().status,'duplicate')
        self.assertEqual(self.journal.get_counts()['handoffs'],1)

    def test_same_body_different_message_is_not_duplicate(self):
        self.commit()
        def change(req,run,out):
            req['response']['source_message_id']='different-message'
            req['response']['email_id']='different-email'
            for trace in (req['trace'],out['trace'],out['handoff']['trace']): trace['response_event_id']='different-event'
        self.assertEqual(self.commit('2',change).status,'committed')
        self.assertEqual(self.journal.get_counts()['analyses'],2)

    def test_reused_event_cannot_change_source_message(self):
        self.commit()
        def change(req,run,out): req['response']['source_message_id']='different-message'
        self.assertEqual(self.commit('2',change).error_code,'NEG_EVENT_CONFLICT')

    def test_new_evidence_can_reanalyze_same_message(self):
        self.commit()
        def change(req,run,out):
            req['response']['reply_evidence_ref']={'ref_id':'evidence','record_hash':'f'*64,'pointer':''}
            req['context_bundle']['bundle_hash']='f'*64
            out['provenance']['context_bundle_hash']='f'*64
        self.assertEqual(self.commit('2',change).status,'committed')

    def test_schema_invalid_output_never_written(self):
        def change(req,run,out): out['execution_authorized']=True
        self.assertEqual(self.commit('1',change).error_code,'NEG_SCHEMA_INVALID')
        self.assertEqual(self.journal.get_counts()['analyses'],0)

    def test_handoff_dependency_graph_rejected(self):
        for case in ('self','missing','duplicate','cycle'):
            with self.subTest(case=case):
                def change(req,run,out):
                    steps=out['handoff']['steps']
                    if case=='self': steps[0]['depends_on']=['step']
                    elif case=='missing': steps[0]['depends_on']=['absent']
                    elif case=='duplicate': steps.append(copy.deepcopy(steps[0]))
                    else:
                        other=copy.deepcopy(steps[0]); other['step_id']='step2'; other['depends_on']=['step']
                        steps[0]['depends_on']=['step2']; steps.append(other)
                self.assertEqual(self.commit(case,change).error_code,'NEG_HANDOFF_GRAPH_INVALID')
        self.assertEqual(self.journal.get_counts()['handoffs'],0)

    def test_tampered_stored_result_never_replayed(self):
        self.commit()
        connection=sqlite3.connect(self.path)
        try:
            row=connection.execute('SELECT result FROM analyses').fetchone()
            altered=json.loads(row[0]); altered['questions']=['tampered']
            connection.execute('UPDATE analyses SET result=?',(json.dumps(altered),)); connection.commit()
        finally: connection.close()
        result=self.commit('2')
        self.assertEqual(result.error_code,'NEG_JOURNAL_INTEGRITY')
        self.assertIsNone(result.result['handoff'])

    def test_rehashed_stored_trace_mismatch_never_replayed(self):
        from negotiator.canonical_hash import canonical_hash
        self.commit()
        connection=sqlite3.connect(self.path)
        try:
            altered=json.loads(connection.execute('SELECT result FROM analyses').fetchone()[0])
            altered['trace']['analysis_id']='different'
            altered['handoff']['trace']['analysis_id']='different'
            connection.execute('UPDATE analyses SET result=?,result_hash=?',(json.dumps(altered),canonical_hash('result',altered))); connection.commit()
        finally: connection.close()
        self.assertEqual(self.commit('2').error_code,'NEG_JOURNAL_INTEGRITY')

    def test_output_diagnostic_must_match_attempt(self):
        def change(req,run,out): out['diagnostic_id']='other'
        self.assertEqual(self.commit('1',change).error_code,'NEG_TRACE_MISMATCH')

    def test_database_constraints_reject_missing_analysis_reference(self):
        connection=self.journal._connect()
        try:
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute('INSERT INTO idempotency VALUES(?,?,?,?,?,?)',('p','analyze','k','a'*64,'missing','2026-12-04T00:00:00Z'))
        finally: connection.close()

    def test_source_message_alias_duplicate(self):
        self.commit()
        def change(req,run,out):
            for trace in (req['trace'],out['trace'],out['handoff']['trace']): trace['response_event_id']='event-alias'
        self.assertEqual(self.commit('2',change).status,'duplicate')

    def test_context_reanalysis_preserves_history_and_invalidates_review(self):
        self.commit()
        def change(req,run,out):
            req['context_bundle']['bundle_hash']='f'*64
            out['provenance']['context_bundle_hash']='f'*64
            out['review_gate'].update(status='accepted_for_analysis',review_id='old-review',reuse_status='matched')
            out['handoff']['review_id']='old-review'
        second=self.commit('2',change)
        self.assertEqual(second.status,'blocked')
        self.assertEqual(second.error_code,'NEG_STALE_REVIEW')
        def clean(req,run,out):
            req['context_bundle']['bundle_hash']='f'*64
            out['provenance']['context_bundle_hash']='f'*64
        self.assertEqual(self.commit('3',clean).status,'committed')
        self.assertEqual(self.journal.get_counts()['analyses'],2)
        self.assertEqual(self.journal.get_analysis('analysis1')['provenance']['context_bundle_hash'],'b'*64)

    def test_run_context_and_id_reuse_rejected(self):
        self.commit()
        def mismatch(req,run,out): run['project_id']='other'
        result=self.commit('2',mismatch)
        self.assertEqual(result.error_code,'NEG_TRACE_MISMATCH')
        self.assertIsNone(result.result['trace'])
        def reuse(req,run,out):
            for trace in (req['trace'],run,out['trace'],out['handoff']['trace']): trace['run_id']='run1'
            req['run_context_id']='run1'
        self.assertEqual(self.commit('3',reuse).error_code,'NEG_ID_REUSE')

    def test_write_failure_rolls_back_all_records(self):
        def fail(stage):
            if stage=='before_commit': raise sqlite3.OperationalError('simulated disk failure')
        self.journal._checkpoint=fail
        result=self.commit()
        self.assertEqual(result.error_code,'NEG_JOURNAL_WRITE_FAILED')
        self.assertIsNone(result.result['handoff'])
        self.assertEqual(self.journal.get_counts()['analyses'],0)

    def test_finite_busy_timeout(self):
        lock=sqlite3.connect(self.path)
        self.addCleanup(lock.close)
        lock.execute('BEGIN IMMEDIATE')
        start=time.monotonic()
        result=self.commit()
        self.assertLess(time.monotonic()-start,2)
        self.assertEqual(result.error_code,'NEG_JOURNAL_BUSY')
        lock.rollback()

    def process(self,suffix,stage=None):
        code = "import sys;sys.path.insert(0,sys.argv[1]);from test_journal import child;child(*sys.argv[2:])"
        return subprocess.Popen([sys.executable,'-B','-c',code,str(ROOT/'tests'),str(self.path),suffix,stage or ''],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)

    def test_two_processes_only_one_handoff(self):
        processes=[self.process('1'),self.process('2')]
        results=[]
        for proc in processes:
            out,err=proc.communicate(timeout=20)
            self.assertEqual(proc.returncode,0,err)
            results.append(out.strip())
        self.assertCountEqual(results,['committed','duplicate'])
        self.assertEqual(self.journal.get_counts()['handoffs'],1)

    def test_actual_process_crash_before_commit(self):
        proc=self.process('1','before_commit'); proc.communicate(timeout=20)
        self.assertEqual(proc.returncode,73)
        self.assertEqual(self.journal.get_counts()['analyses'],0)
        self.assertEqual(self.commit('2').status,'committed')

    def test_actual_process_crash_after_commit(self):
        proc=self.process('1','after_commit'); proc.communicate(timeout=20)
        self.assertEqual(proc.returncode,73)
        self.assertEqual(self.commit('2').status,'duplicate')
        self.assertEqual(self.journal.get_counts()['handoffs'],1)


def child(path,suffix,stage):
    from negotiator.journal import Journal
    journal=Journal(path,busy_timeout_ms=1500)
    if stage:
        journal._checkpoint=lambda point: os._exit(73) if point==stage else None
    result=journal.commit(*fixture(suffix),attempt_id='attempt'+suffix,diagnostic_id='diagnostic'+suffix)
    print(result.status)


if __name__=='__main__': unittest.main()
