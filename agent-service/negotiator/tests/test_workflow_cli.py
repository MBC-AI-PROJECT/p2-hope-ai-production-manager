"""실제 Offline Runtime·Mock·CLI 및 호출 차단 계측 시험."""
import importlib.util
import json
import socket
import subprocess
import sys
from pathlib import Path
import unittest
from test_proposal_lifecycle import ProposalTests


class WorkflowTests(ProposalTests):
    # H 테스트를 중복 상속하지 않도록 아래에서 신규 메서드만 별도 클래스에 복사한다.
    def workflow_setup(self):
        self.assertIsNotNone(importlib.util.find_spec('negotiator.workflow'),'Workflow 구현 필요')
        from negotiator.workflow import Workflow
        self.workflow=Workflow(self.j)

    def test_W01_runtime_analysis_and_review_separate(self):
        self.workflow_setup(); result=self.workflow.analyze_case(self.c,None)
        self.assertEqual(result['status'],'committed'); self.assertEqual(self.j.review_count(),0)
        self.assertIsNone(self.j.workflow_state('P1').result['handoff'])

    def test_W02_mock_success_duplicate_count(self):
        self.workflow_setup(); self.ready(); self.finalize()
        self.assertEqual(self.workflow.offer('AN1')['status'],'received')
        self.assertEqual(self.workflow.offer('AN1')['status'],'duplicate')
        self.assertEqual(self.workflow.metrics()['mock_calls'],2)
        self.assertEqual(self.workflow.metrics()['mock_receipts'],1)

    def test_W03_mock_timeout_and_unknown_retry(self):
        self.workflow_setup(); self.ready(); self.finalize()
        self.assertEqual(self.workflow.offer('AN1',fault='timeout')['status'],'timeout')
        self.assertEqual(self.workflow.offer('AN1',fault='unknown')['status'],'unknown')
        self.assertEqual(self.workflow.offer('AN1')['status'],'duplicate')

    def test_W04_stale_offer(self):
        from test_review_lifecycle import case
        self.workflow_setup(); self.ready(); self.finalize(); self.analyze(case('-2',1),'AN1')
        self.assertEqual(self.workflow.offer('AN1')['status'],'blocked')
        self.assertEqual(self.workflow.metrics()['mock_receipts'],0)

    def test_W05_network_audit(self):
        self.workflow_setup()
        from negotiator.offline_guard import OfflineMeter
        with OfflineMeter() as meter:
            with self.assertRaises(PermissionError): socket.getaddrinfo('example.invalid',443)
        self.assertEqual(meter.counts['network_attempts'],1)
        self.assertEqual(meter.counts['network_successes'],0)

    def test_W06_gateways_blocked(self):
        self.workflow_setup()
        from negotiator.offline_guard import OfflineMeter
        with OfflineMeter() as meter:
            for kind in ('backend','agent','llm'):
                with self.assertRaises(PermissionError): meter.external(kind)
                self.assertEqual(meter.counts[kind+'_attempts'],1)

    def test_W07_execution_trace(self):
        self.workflow_setup(); self.workflow.analyze_case(self.c,None)
        rows=self.workflow.traces('P1')
        self.assertEqual(len(rows),1); self.assertEqual(rows[0]['trace']['analysis_id'],'AN1')
        self.assertIn('elapsed_ms',rows[0]); self.assertIn('stages',rows[0]); self.assertEqual(rows[0]['mode'],'offline_mock')

    def test_W08_cli_all_scenarios(self):
        self.workflow_setup()
        from test_review_lifecycle import ROOT
        path=Path(self.tmp.name)/'cli.sqlite3'
        p=subprocess.run([sys.executable,'-B',str(ROOT/'tools/negotiator_cli.py'),'--db',str(path),'demo','all'],capture_output=True,text=True,encoding='utf-8',timeout=60)
        self.assertEqual(p.returncode,0,p.stderr)
        data=json.loads(p.stdout); self.assertEqual(len(data['scenarios']),9)
        self.assertTrue(all(v==0 for k,v in data['external_calls'].items()))
        by={r['scenario']:r for r in data['scenarios']}
        for label in ('A','B','C','D1','D2','E','F','G'):
            self.assertEqual(by[label]['finalize']['status'],'committed',by[label])
        self.assertEqual(by['H']['analysis']['status'],'blocked')

    def test_W09_mock_error(self):
        self.workflow_setup(); self.ready(); self.finalize()
        self.assertEqual(self.workflow.offer('AN1',fault='error')['status'],'error')
        self.assertEqual(self.workflow.metrics()['mock_receipts'],0)


_methods={name:value for name,value in WorkflowTests.__dict__.items() if name.startswith('test_W') or name=='workflow_setup'}
for name in ('setUp','analyze','record','accept','finalize','ready'):
    _methods[name]=getattr(ProposalTests,name)
WorkflowTests=type('WorkflowTests',(unittest.TestCase,),_methods)
# imported 테스트 클래스가 discovery에 다시 포함되지 않게 제거한다.
del ProposalTests
