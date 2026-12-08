import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import numpy as np
from experiments.communication_bert.core import ROOT,DATA,read_rows,read_reviews,validate_rows,reviewed_rows
from experiments.communication_bert.pipeline import export_predictions,assert_provenance


class WorkflowTests(unittest.TestCase):
    def test_actual_dataset_counts_and_provisional_gate(self):
        rows=read_rows()
        report=validate_rows(rows)
        self.assertEqual(report['errors'],[])
        self.assertEqual(len(rows),210)
        self.assertEqual(report['families'],35)
        self.assertEqual(report['languages'],{'test/en':30,'test/ko':30,'train/en':60,'train/ko':60,'validation/en':15,'validation/ko':15})
        self.assertTrue(all(r['label_status']=='provisional' for r in rows))
        with self.assertRaisesRegex(ValueError,'REVIEW_REQUIRED'):
            reviewed_rows(rows,read_reviews())

    def test_real_cli_guards_before_training_or_test(self):
        for module in ['train','evaluate']:
            result=subprocess.run([sys.executable,'-B','-m',f'experiments.communication_bert.{module}',
                '--run-name','test-must-not-create'],cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
            self.assertEqual(result.returncode,2,result.stdout+result.stderr)
            self.assertIn('REVIEW_REQUIRED',result.stderr)
            self.assertFalse((ROOT/'outputs/bert/test-must-not-create').exists())

    def test_stale_run_manifest_rejected(self):
        with self.assertRaisesRegex(ValueError,'STALE_RUN'):
            assert_provenance({'provenance':{}})

    def test_error_analysis_records_high_risk_case(self):
        (ROOT/'temp').mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT/'temp') as directory:
            path=Path(directory)/'errors.csv'
            rows=[dict(sample_id='fixture',language='en',scenario_family_id='fixture',text='Only if approved.',label='conditional_acceptance')]
            export_predictions(path,rows,np.array([[.01,.01,.01,.01,.95,.01]]),.9)
            with path.open(encoding='utf-8-sig',newline='') as f:
                item=list(csv.DictReader(f))[0]
            self.assertEqual(item['conditional_to_explicit'],'True')
            self.assertEqual(item['accepted'],'True')
            self.assertEqual(item['truth'],'conditional_acceptance')

    def test_encoder_frozen_head_trainable_without_training(self):
        from experiments.communication_bert.runtime import configure,freeze_encoder
        configure()
        from transformers import DistilBertConfig,DistilBertForSequenceClassification
        model=DistilBertForSequenceClassification(DistilBertConfig(vocab_size=32,dim=12,hidden_dim=24,n_layers=1,n_heads=3,num_labels=6))
        trainable=freeze_encoder(model)
        self.assertTrue(trainable)
        self.assertFalse(any(p.requires_grad for p in model.distilbert.parameters()))
        self.assertTrue(all(p.requires_grad for p in model.classifier.parameters()))
        self.assertTrue(all(p.requires_grad for p in model.pre_classifier.parameters()))
        self.assertEqual({id(p) for p in trainable},{id(p) for n,p in model.named_parameters() if n.startswith(('classifier.','pre_classifier.'))})
