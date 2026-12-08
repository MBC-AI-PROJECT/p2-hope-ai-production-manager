import unittest
import numpy as np
from experiments.communication_bert.metrics import summarize, choose_threshold


class MetricTests(unittest.TestCase):
    def test_confusion_and_high_risk_direction(self):
        p=np.eye(6)[[0,4,4,3]] * .94 + .01
        r=summarize([0,3,4,3],p,.5)
        self.assertAlmostEqual(r['accuracy'],.75)
        self.assertEqual(r['confusion_matrix'][3][4],1)
        self.assertEqual(r['conditional_to_explicit']['count'],1)
        self.assertAlmostEqual(r['conditional_to_explicit']['rate'],.5)

    def test_no_acceptance_and_absent_classes_finite(self):
        r=summarize([0],[[.6,.08,.08,.08,.08,.08]],None)
        self.assertEqual(r['selective']['accepted'],0)
        self.assertIsNone(r['selective']['accuracy'])
        self.assertEqual(r['conditional_to_explicit']['rate'],0)

    def test_threshold_uses_validation_only(self):
        with self.assertRaises(ValueError):
            choose_threshold([0],[[1,0,0,0,0,0]],split='test')

    def test_threshold_excludes_dangerous_confident_error(self):
        p=np.array([[.96,.01,.01,.01,.005,.005],[.02,.02,.02,.02,.90,.02]])
        choice=choose_threshold([0,3],p)
        self.assertAlmostEqual(choice['threshold'],.95)
        self.assertEqual(choice['accepted'],1)

    def test_no_safe_threshold_abstains_all(self):
        choice=choose_threshold([3],[[0,0,0,0,1,0]])
        self.assertIsNone(choice['threshold'])

    def test_bad_probabilities_and_lengths_rejected(self):
        for y,p in [([],[]),([0],[[float('nan')]*6]),([0,1],[[1,0,0,0,0,0]]),
                    ([6],[[1,0,0,0,0,0]]),([0],[[2,0,0,0,0,0]])]:
            with self.subTest(y=y),self.assertRaises(ValueError):
                summarize(y,p)
