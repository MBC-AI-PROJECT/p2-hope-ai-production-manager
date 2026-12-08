import unittest
import json
import socket
from pathlib import Path
from unittest.mock import patch
from experiments.communication_bert.accelerated import require_training_approval,frozen_manifest
from experiments.communication_bert.compare import require_paid_approval,route_hybrid,parse_response,payload_for,configuration,estimate_cost,execute_live,main


class AcceleratedTests(unittest.TestCase):
    def test_training_needs_explicit_execution_approval(self):
        with self.assertRaisesRegex(ValueError,'TRAINING_APPROVAL_REQUIRED'):
            require_training_approval(False)

    def test_paid_approval_rejects_pending_or_wrong_binding(self):
        for approval in [{},{'approved':False},{'approved':True,'experiment_sha256':'old'}]:
            with self.subTest(approval=approval),self.assertRaises(ValueError):
                require_paid_approval(approval,'current')

    def test_hybrid_routes_uncertain_rows_to_llm(self):
        self.assertEqual(route_hybrid('explicit_acceptance',False,'conditional_acceptance'),'conditional_acceptance')
        self.assertEqual(route_hybrid('rejected',True,'question'),'rejected')

    def test_hybrid_missing_fallback_is_not_a_prediction(self):
        with self.assertRaises(ValueError):
            route_hybrid('question',False,None)

    def test_refusal_truncation_invalid_json_and_label_rejected(self):
        for response in [{'status':'incomplete'}, {'status':'completed','output':[{'content':[{'type':'refusal','refusal':'no'}]}]},
                         {'status':'completed','output':[{'content':[{'type':'output_text','text':'{"label":"no_response"}'}]}]},
                         {'status':'completed','output':[{'content':[{'type':'output_text','text':'bad json'}]}]}]:
            with self.subTest(response=response),self.assertRaises(ValueError):
                parse_response(response)

    def test_manifest_refuses_provisional_rows(self):
        with self.assertRaises(ValueError):
            frozen_manifest([{'label_status':'provisional'}],{})

    def test_request_never_includes_ground_truth_or_split_metadata(self):
        r={'text':'Could you explain the schedule?','scope':'existing_proposal_response','label':'question','split':'test','sample_id':'secret-id'}
        first=payload_for(r,configuration())
        r.update(label='rejected',split='train',sample_id='different')
        self.assertEqual(first,payload_for(r,configuration()))
        self.assertEqual(set(json.loads(first['input'])),{'scope','customer_text'})

    def test_valid_structured_response_parsed(self):
        r={'status':'completed','output':[{'type':'reasoning'},{'type':'message','content':[{'type':'output_text','text':'{"label":"conditional_acceptance"}'}]}]}
        self.assertEqual(parse_response(r),'conditional_acceptance')

    def test_cost_uses_per_million_and_counts_reasoning_output(self):
        c={'input_usd_per_million':2,'output_usd_per_million':10}
        self.assertAlmostEqual(estimate_cost(60,800,256,c),.2496)
        self.assertEqual(estimate_cost(0,800,256,c),0)

    def test_default_and_pending_execution_cannot_reach_network(self):
        def denied(*a,**k): raise AssertionError('network reached')
        with patch.object(socket.socket,'connect',denied),patch('urllib.request.urlopen',denied):
            with self.assertRaisesRegex(ValueError,'PAID_EXECUTION_DISABLED'): main([])
            with self.assertRaisesRegex(ValueError,'PAID_APPROVAL_REQUIRED'):
                execute_live(Path('unused'),[],'hash',{}, {'approved':False})

    def test_bad_paid_approval_types_are_rejected(self):
        for value in [None,[],True, 'approved']:
            with self.subTest(value=value),self.assertRaises(ValueError):
                require_paid_approval(value,'hash')
