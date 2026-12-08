import json
import tempfile
import unittest
from pathlib import Path
from experiments.communication_bert import pipeline,runtime
from experiments.communication_bert.core import ROOT,read_rows,file_hash,MODEL_ID,REVISION


class ReviewFindingTests(unittest.TestCase):
    def test_effective_labels_cannot_destroy_class_balance(self):
        self.assertTrue(hasattr(pipeline,'validate_effective_labels'))
        rows=[dict(r,label='question',label_status='human_reviewed') for r in read_rows()]
        with self.assertRaisesRegex(ValueError,'REBALANCE_REQUIRED'):
            pipeline.validate_effective_labels(rows)

    def test_runtime_refuses_modified_cache(self):
        self.assertTrue(hasattr(runtime,'verify_snapshot'))
        with tempfile.TemporaryDirectory(dir=ROOT/'temp') as d:
            p=Path(d)
            files=[]
            for name in ['config.json','model.safetensors','tokenizer.json','tokenizer_config.json','vocab.txt','README.md']:
                (p/name).write_text('original')
                files.append(dict(name=name,bytes=8,sha256=file_hash(p/name)))
            manifest=dict(model_id=MODEL_ID,revision=REVISION,license='apache-2.0',files=files)
            runtime.verify_snapshot(p,manifest)
            (p/'config.json').write_text('modified')
            with self.assertRaisesRegex(ValueError,'MODEL_INTEGRITY: config.json'):
                runtime.verify_snapshot(p,manifest)

    def test_incomplete_run_cannot_be_evaluated(self):
        self.assertTrue(hasattr(pipeline,'require_completed_run'))
        with tempfile.TemporaryDirectory(dir=ROOT/'temp') as d:
            p=Path(d)
            (p/'run-status.json').write_text('{"status":"RUNNING"}')
            with self.assertRaises(ValueError):
                pipeline.require_completed_run(p)

    def test_completed_run_requires_matching_manifest_hash(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'temp') as d:
            p=Path(d); (p/'manifest.json').write_text('{}')
            (p/'run-status.json').write_text(json.dumps(dict(status='COMPLETE',manifest_sha256=file_hash(p/'manifest.json'))))
            pipeline.require_completed_run(p)
            (p/'manifest.json').write_text('{"changed":true}')
            with self.assertRaises(ValueError):
                pipeline.require_completed_run(p)

    def test_bad_threshold_rejected_before_test_open(self):
        self.assertTrue(hasattr(pipeline,'validate_selection'))
        for v in [float('nan'),-1,2,'0.5',True]:
            with self.subTest(v=v),self.assertRaises(ValueError):
                pipeline.validate_selection({'selection_split':'validation','policy':'confidence_threshold','threshold':v})
        with self.assertRaises(ValueError):
            pipeline.validate_selection({'selection_split':'test','policy':'abstain_all','threshold':None})

    def test_same_test_cannot_be_opened_under_another_run_name(self):
        self.assertTrue(hasattr(pipeline,'reserve_final_test'))
        rows=read_rows()
        with tempfile.TemporaryDirectory(dir=ROOT/'temp') as d:
            pipeline.reserve_final_test(rows,'first-run',Path(d))
            with self.assertRaisesRegex(ValueError,'TEST_ALREADY_OPENED'):
                pipeline.reserve_final_test(rows,'another-run',Path(d))
            corrected=[dict(r,label='question') for r in rows]
            with self.assertRaisesRegex(ValueError,'TEST_ALREADY_OPENED'):
                pipeline.assert_test_unopened(corrected,Path(d))

    def test_effective_balanced_label_correction_is_allowed(self):
        rows=read_rows()
        # Same language/split, different intent: a reciprocal correction keeps balance.
        rows[0]['label'],rows[2]['label']=rows[2]['label'],rows[0]['label']
        self.assertEqual(pipeline.validate_effective_labels(rows)['errors'],[])
