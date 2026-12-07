"""독립 리뷰에서 발견한 입력·관계·Trace 경계의 재현 시험."""
import copy
import importlib.util
import json
from contextlib import closing
from pathlib import Path
import subprocess
import sys
import unittest
from test_proposal_lifecycle import ProposalTests
from test_review_lifecycle import ROOT
from test_review_lifecycle import case
from check_step02c_preflight import new_attempt
from negotiator.workflow import Workflow


class ReviewFindings(unittest.TestCase):
    setUp=ProposalTests.setUp
    analyze=ProposalTests.analyze
    record=ProposalTests.record
    accept=ProposalTests.accept
    finalize=ProposalTests.finalize
    ready=ProposalTests.ready

    def cli(self,*args):
        p=subprocess.run([sys.executable,'-B',str(ROOT/'tools/negotiator_cli.py'),'--db',str(self.path),*args],capture_output=True,text=True,encoding='utf-8',timeout=30)
        self.assertNotIn('Traceback',p.stderr); return p,json.loads(p.stdout)

    def test_F01_duplicate_json_keys(self):
        source=(ROOT/'demo/A.input.json').read_text(encoding='utf-8')
        path=Path(self.tmp.name)/'duplicate.json'
        path.write_text(source.replace('"request": {','"request": {}, "request": {',1),encoding='utf-8')
        p,value=self.cli('analyze','--input',str(path))
        self.assertEqual(p.returncode,2); self.assertEqual(value['status'],'blocked')

    def corrupt_final_review(self):
        self.analyze(); pending=self.record(decision='pending'); self.accept(pending)
        accepted=self.record(); accepted['review_id']='ACCEPTED'; receiver=self.cls(self.path,synthetic_review_hashes={__import__('negotiator.canonical_hash',fromlist=['canonical_hash']).canonical_hash('record',accepted)})
        self.assertEqual(receiver.submit_review(accepted,idempotency_key='RK2',expected_current_analysis_id='AN1').status,'committed')
        self.finalize()
        with closing(self.j._connect()) as db:
            db.execute('DROP TRIGGER proposal_handoffs_UPDATE')
            db.execute('UPDATE proposal_handoffs SET review_id=?,review_version=1',(pending['review_id'],)); db.commit()

    def test_F02_final_row_review_relationship(self):
        self.corrupt_final_review()
        self.assertEqual(self.finalize().status,'blocked')
        self.assertEqual(self.j.workflow_state('P1').status,'blocked')
        self.assertEqual(Workflow(self.j).offer('AN1')['status'],'blocked')
        with self.assertRaises(Exception): self.j.handoff_history('P1')

    def test_F03_cli_query_error_not_null_success(self):
        self.corrupt_final_review(); p,value=self.cli('handoff','AN1')
        self.assertEqual(p.returncode,2); self.assertEqual(value['status'],'blocked')
        p,value=self.cli('offer','MISSING'); self.assertEqual(p.returncode,2)

    def test_F04_unverified_trace_not_recorded_as_project(self):
        c=copy.deepcopy(self.c); c[0]['trace']['injected']='미검증 내용'
        w=Workflow(self.j); result=w.analyze_case(c,None)
        self.assertEqual(result['status'],'blocked'); self.assertEqual(w.traces('P1'),[])

    def test_F05_equivalent_retry_uses_original_analysis(self):
        w=Workflow(self.j); self.assertEqual(w.analyze_case(self.c,None)['status'],'committed')
        result=w.analyze_case(new_attempt(self.c,'-retry'),'AN1')
        self.assertEqual(result['status'],'duplicate'); self.assertEqual(len(w.traces('P1')),2)
        self.assertEqual(w.traces('P1')[-1]['original_analysis_id'],'AN1')

    def test_F06_demo_does_not_hide_blocked_review(self):
        p,_=self.cli('demo','A'); self.assertEqual(p.returncode,0)
        config=json.loads((ROOT/'demo/config.json').read_text(encoding='utf-8')); config['synthetic_review_hashes']=[]
        path=Path(self.tmp.name)/'config.json'; path.write_text(json.dumps(config),encoding='utf-8')
        p,value=self.cli('--config',str(path),'demo','A')
        self.assertEqual(p.returncode,2); self.assertEqual(value['status'],'blocked')

    def test_F07_same_business_subject_not_finalized_again(self):
        self.ready(); self.finalize(); old=self.j.get_proposal('AN1')
        c=case('-2',1); self.analyze(c,'AN1'); r=self.record(c); r['review_id']='NEW-REVIEW'
        self.assertEqual(self.accept(r,c).status,'committed')
        self.assertEqual(self.j.get_proposal('AN1-2')['subject_hash'],old['subject_hash'])
        self.assertEqual(self.finalize('AN1-2','OTHER').status,'blocked')
        self.assertEqual(len(self.j.handoff_history('P1')),1)


del ProposalTests
