import json
import tempfile
import unittest
from pathlib import Path
from experiments.communication_bert import compare,pipeline,accelerated
from experiments.communication_bert.core import ROOT,file_hash


class AcceleratedIntegrityTests(unittest.TestCase):
    def test_paid_execution_has_exclusive_persistent_reservation(self):
        self.assertTrue(hasattr(compare,'reserve_paid_execution'))
        with tempfile.TemporaryDirectory(dir=ROOT/'temp') as d:
            compare.reserve_paid_execution(Path(d),'hash')
            with self.assertRaisesRegex(ValueError,'PAID_EXECUTION_ALREADY_RESERVED'):
                compare.reserve_paid_execution(Path(d),'hash')

    def test_request_snapshot_rejects_different_prompt_bytes(self):
        self.assertTrue(hasattr(compare,'load_request_snapshot'))
        with tempfile.TemporaryDirectory(dir=ROOT/'temp') as d:
            p=Path(d);c=p/'config.json';t=p/'prompt.txt'
            c.write_text('{}');t.write_text('original')
            b={'comparison_config_sha256':file_hash(c),'comparison_prompt_sha256':file_hash(t)}
            config,prompt=compare.load_request_snapshot(b,c,t)
            t.write_text('modified')
            self.assertEqual(prompt,'original')
            with self.assertRaisesRegex(ValueError,'COMPARISON_CHANGED'):
                compare.load_request_snapshot(b,c,t)

    def test_final_export_rejects_missing_or_modified_evaluation_completion(self):
        self.assertTrue(hasattr(pipeline,'require_completed_evaluation'))
        with tempfile.TemporaryDirectory(dir=ROOT/'temp') as d:
            p=Path(d);final=p/'final-test';final.mkdir()
            (p/'manifest.json').write_text('{}')
            for name in ['metrics.json','error-analysis.csv']: (final/name).write_text('original')
            manifest_hash=file_hash(p/'manifest.json')
            (final/'opened.json').write_text(json.dumps({'manifest_sha256':manifest_hash}))
            with self.assertRaises(ValueError): pipeline.require_completed_evaluation(p)
            value=dict(status='COMPLETE',manifest_sha256=manifest_hash,metrics_sha256=file_hash(final/'metrics.json'),predictions_sha256=file_hash(final/'error-analysis.csv'))
            (final/'completed.json').write_text(json.dumps(value))
            pipeline.require_completed_evaluation(p)
            (final/'metrics.json').write_text('copied from another run')
            with self.assertRaises(ValueError): pipeline.require_completed_evaluation(p)

    def test_frozen_artifact_checked_before_test_open(self):
        self.assertTrue(hasattr(accelerated,'verify_frozen_artifact'))
        with tempfile.TemporaryDirectory(dir=ROOT/'temp') as d:
            p=Path(d)/'manifest.json'
            value=dict(provenance={},effective_rows=[],comparison_config_sha256=file_hash(ROOT/'experiments/communication_bert/comparison_config.json'),comparison_prompt_sha256='different')
            p.write_text(json.dumps(value))
            with self.assertRaisesRegex(ValueError,'FROZEN_MANIFEST_CHANGED'):
                accelerated.verify_frozen_artifact(p,file_hash(p),[],{})
