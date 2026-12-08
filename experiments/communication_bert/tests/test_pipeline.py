import json
import unittest
from experiments.communication_bert.core import ROOT
from experiments.communication_bert.pipeline import validate_config,output_path


class PipelineTests(unittest.TestCase):
    def test_invalid_training_config_rejected(self):
        c=json.loads((ROOT/'experiments/communication_bert/config.json').read_text())
        for patch in [dict(batch_size=0),dict(max_length=513),dict(epochs=-1),
                      dict(learning_rate=float('nan')),dict(freeze_encoder=False),
                      dict(device='cpu'),dict(seed=True),dict(selection_metric='test_accuracy')]:
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                validate_config(dict(c,**patch))

    def test_output_cannot_escape_workspace(self):
        for name in ['../outside','C:/outside','a/b','', '.','..']:
            with self.subTest(name=name),self.assertRaises(ValueError):
                output_path(name)

    def test_valid_output_confined(self):
        self.assertEqual(output_path('head-seed42'),ROOT/'outputs/bert/head-seed42')
