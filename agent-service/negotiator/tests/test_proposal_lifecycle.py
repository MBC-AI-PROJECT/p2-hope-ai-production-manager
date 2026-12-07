"""H01~H22: 합성 Proposal 및 Handoff 계약의 실제 저장 시험."""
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
from concurrent.futures import ThreadPoolExecutor
import unittest
from test_review_lifecycle import case, review, ROOT
from negotiator.canonical_hash import canonical_hash


class ProposalTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec('negotiator.proposal_journal'),'Proposal 구현 필요')
        from negotiator.proposal_journal import ProposalJournal
        self.cls=ProposalJournal
        self.tmp=tempfile.TemporaryDirectory(dir=ROOT/'.local'); self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'proposal.sqlite3'; self.j=self.cls(self.path,busy_timeout_ms=3000)
        self.c=case()

    def analyze(self,c=None,expected=None,j=None):
        c=c or self.c
        return (j or self.j).analyze(json.dumps(c[0]),json.dumps(c[1]),c[2],c[3],synthetic_test_anchor=c[4],
            source_root=ROOT/'references',expected_current_analysis_id=expected,
            attempt_id='ATT-'+c[0]['trace']['analysis_id'],diagnostic_id='DIAG-'+c[0]['trace']['analysis_id'])

    def record(self,c=None,decision='accepted'):
        c=c or self.c; r=review(c,decision=decision)
        p=self.j.get_proposal(c[0]['trace']['analysis_id'])
        r['binding']=p['binding']; r['binding_hash']=canonical_hash('review_binding',r['binding'])
        return r

    def accept(self,r=None,c=None):
        r=r or self.record(c); receiver=self.cls(self.path,synthetic_review_hashes={canonical_hash('record',r)})
        return receiver.submit_review(r,idempotency_key='RK-'+r['target_trace']['analysis_id'],expected_current_analysis_id=r['target_trace']['analysis_id'])

    def finalize(self,aid='AN1',key='HK',j=None,expected_hash=None):
        p=self.j.get_proposal(aid)
        return (j or self.j).finalize_handoff(aid,idempotency_key=key,expected_subject_hash=expected_hash or p['subject_hash'])

    def ready(self):
        self.assertEqual(self.analyze().status,'committed'); self.assertEqual(self.accept().status,'committed')

    def test_H01_proposal_before_review(self):
        self.analyze(); p=self.j.get_proposal('AN1')
        self.assertTrue(p['subject']['handoff_steps']); self.assertEqual(self.j.review_count(),0)

    def test_H02_steps_bound_in_subject(self):
        self.analyze(); p=self.j.get_proposal('AN1')
        self.assertEqual(canonical_hash('proposal',p['subject']),p['binding']['review_subject_hash'])
        changed=copy.deepcopy(p['subject']); changed['handoff_steps']=[]
        self.assertNotEqual(canonical_hash('proposal',changed),p['subject_hash'])

    def test_H03_review_saved(self): self.ready()

    def test_H04_changed_step_blocked(self):
        self.ready(); self.assertEqual(self.finalize(expected_hash='f'*64).status,'blocked')

    def test_H05_context_change_blocks_old(self):
        self.ready(); self.analyze(case('-2',1),'AN1')
        self.assertEqual(self.finalize().error_code,'NEG_STALE_HANDOFF')

    def test_H06_final_handoff_matches(self):
        self.ready(); r=self.finalize(); self.assertEqual(r.status,'committed')
        self.assertEqual(r.result['handoff']['steps'],self.j.get_proposal('AN1')['subject']['handoff_steps'])

    def test_H07_original_unchanged(self):
        self.analyze(); before=self.j.get_analysis('AN1'); self.accept(); self.finalize()
        self.assertEqual(self.j.get_analysis('AN1'),before); self.assertIsNone(before['handoff'])

    def test_H08_duplicate(self):
        self.ready(); first=self.finalize()
        for key in ('HK','OTHER'):
            again=self.finalize(key=key); self.assertEqual(again.status,'duplicate'); self.assertEqual(again.result,first.result)
        self.assertEqual(len(self.j.handoff_history('P1')),1)

    def test_H09_key_conflict(self):
        self.ready(); self.finalize()
        self.assertEqual(self.finalize(expected_hash='f'*64).error_code,'NEG_HANDOFF_IDEMPOTENCY_CONFLICT')

    def test_H10_changed_review_no_duplicate(self):
        self.ready(); self.finalize(); r=self.record(); r['review_id']='OTHER'
        self.assertEqual(self.accept(r).status,'blocked')
        self.assertEqual(self.finalize(key='NEW').status,'duplicate')
        self.assertEqual(len(self.j.handoff_history('P1')),1)

    def test_H11_pending_no_final(self):
        self.analyze(); self.assertEqual(self.finalize().error_code,'NEG_REVIEW_REQUIRED')
        state=self.j.workflow_state('P1'); self.assertIsNone(state.result['handoff'])
        self.assertTrue(all(s['action'] in ('CLARIFY_CUSTOMER','RESOLVE_CONTEXT','WAIT','REVIEW_POLICY') for s in state.result['draft_steps']))

    def test_H12_rejected_and_blocked(self):
        self.analyze(); self.accept(self.record(decision='rejected'))
        self.assertEqual(self.finalize().status,'blocked')
        self.assertEqual(self.j.finalize_handoff('MISSING',idempotency_key='K',expected_subject_hash='a'*64).status,'blocked')

    def test_H13_other_target(self):
        self.analyze(); r=self.record(); r['target_trace']['project_id']='OTHER'
        self.assertEqual(self.accept(r).status,'blocked')

    def test_H14_graph_and_change_ids(self):
        from negotiator.proposal_builder import validate_steps
        self.analyze(); p=self.j.get_proposal('AN1'); out=self.j.get_analysis('AN1')
        for kind in ('duplicate','missing','cycle','unknown_change'):
            steps=copy.deepcopy(p['subject']['handoff_steps'])
            if kind=='duplicate': steps.append(copy.deepcopy(steps[0]))
            elif kind=='missing': steps[0]['depends_on']=['NO']
            elif kind=='cycle': steps[0]['depends_on']=[steps[0]['step_id']]
            else: steps[0]['change_ids']=['NO']
            with self.assertRaises(ValueError): validate_steps(steps,out)

    def test_H15_context_race(self):
        self.ready(); locked=threading.Event(); go=threading.Event()
        def hook(stage):
            if stage=='analysis_before_current': locked.set(); self.assertTrue(go.wait(10))
        other=self.cls(self.path,busy_timeout_ms=3000); other._checkpoint=hook
        with ThreadPoolExecutor(2) as pool:
            f=pool.submit(self.analyze,case('-2',1),'AN1',other); self.assertTrue(locked.wait(10))
            h=pool.submit(self.finalize); go.set()
            self.assertEqual(f.result().status,'committed'); self.assertEqual(h.result().error_code,'NEG_STALE_HANDOFF')

    def child(self,stage='',query=False):
        code="import sys;sys.path.insert(0,sys.argv[1]);from test_proposal_lifecycle import child;child(*sys.argv[2:])"
        return subprocess.Popen([sys.executable,'-B','-c',code,str(ROOT/'tests'),str(self.path),stage,'query' if query else 'finalize'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)

    def test_H16_restart(self):
        self.ready(); self.finalize(); p=self.child(query=True); out,err=p.communicate(timeout=20)
        self.assertEqual(p.returncode,0,err); self.assertEqual(out.strip(),'1')

    def test_H17_crash_before(self):
        self.ready(); p=self.child('handoff_before_commit'); p.communicate(timeout=20)
        self.assertEqual(p.returncode,73); self.assertEqual(len(self.j.handoff_history('P1')),0)
        self.assertEqual(self.finalize().status,'committed')

    def test_H18_crash_after(self):
        self.ready(); p=self.child('handoff_after_commit'); p.communicate(timeout=20)
        self.assertEqual(p.returncode,73); self.assertEqual(self.finalize().status,'duplicate')

    def test_H19_write_failure(self):
        self.ready()
        def fail(stage):
            if stage=='handoff_before_commit': raise sqlite3.OperationalError('합성 저장 실패')
        self.j._checkpoint=fail; self.assertEqual(self.finalize().error_code,'NEG_JOURNAL_WRITE_FAILED')
        self.assertFalse(self.j.handoff_history('P1'))

    def test_H20_migration_preservation(self):
        from negotiator.review_journal import ReviewJournal
        path=Path(self.tmp.name)/'old.sqlite3'; old=ReviewJournal(path)
        c=self.c; old.analyze(json.dumps(c[0]),json.dumps(c[1]),c[2],c[3],synthetic_test_anchor=c[4],source_root=ROOT/'references',expected_current_analysis_id=None,attempt_id='OLD',diagnostic_id='OLD')
        before=old.get_analysis('AN1'); migrated=self.cls(path); self.cls(path)
        self.assertEqual(migrated.get_analysis('AN1'),before); self.assertIsNone(migrated.get_proposal('AN1'))

    def test_H21_history_not_current(self):
        self.ready(); self.finalize(); self.analyze(case('-2',1),'AN1')
        state=self.j.workflow_state('P1'); self.assertIsNone(state.result['handoff']); self.assertEqual(len(self.j.handoff_history('P1')),1)
        self.assertEqual(self.finalize().status,'blocked')

    def test_H22_trust_and_authority(self):
        c=list(case()); c[4]=None; self.assertEqual(self.analyze(c).status,'blocked')
        self.ready(); r=self.finalize()
        self.assertFalse(r.result['execution_authorized']); self.assertFalse(r.result['handoff']['execution_authorized'])
        for key in ('customer_acceptance_confirmed','internal_approval_granted','execution_authorized'):
            self.assertIs(r.result['review_gate'][key],False)


def child(path,stage,action):
    from negotiator.proposal_journal import ProposalJournal
    j=ProposalJournal(path,busy_timeout_ms=3000)
    if action=='query': print(len(j.handoff_history('P1'))); return
    if stage: j._checkpoint=lambda s:os._exit(73) if s==stage else None
    print(j.finalize_handoff('AN1',idempotency_key='HK',expected_subject_hash=j.get_proposal('AN1')['subject_hash']).status)
