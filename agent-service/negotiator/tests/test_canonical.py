import unittest
import hashlib
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from negotiator.canonical_hash import (strict_loads, canonical_hash, body_hash, raw_sha256, record_hash, request_hash)

class CanonicalTests(unittest.TestCase):
    def test_rfc_number_serialization(self):
        values=strict_loads('[333333333.33333329,1E30,4.50,2e-3,0.000000000000000000000000001]')
        expected=b'{"canonicalization_version":"jcs-rfc8785.v1","payload":[333333333.3333333,1e+30,4.5,0.002,1e-27],"purpose":"record"}'
        self.assertEqual(canonical_hash('record',values),hashlib.sha256(expected).hexdigest())
    def test_strict_rejections(self):
        for raw in ['{"a":1,"a":2}', 'NaN', 'Infinity', '1e400', '1e-400', '9007199254740992', '9007199254740993.0', '"\\ud800"', '{"\\udfff":1}']:
            with self.subTest(raw=raw), self.assertRaises(ValueError): strict_loads(raw)
    def test_normal_numbers(self):
        self.assertEqual(strict_loads('{"score":0.875,"n":1.0}'), {'score':0.875,'n':1.0})
        self.assertEqual(canonical_hash('record', 1), canonical_hash('record', 1.0))
        self.assertEqual(strict_loads('5e-324'),5e-324)
    def test_known_envelope_bytes(self):
        expected=b'{"canonicalization_version":"jcs-rfc8785.v1","payload":{"n":0,"score":0.875},"purpose":"record"}'
        self.assertEqual(canonical_hash('record',{'score':0.875,'n':-0.0}),hashlib.sha256(expected).hexdigest())
    def test_unicode_not_normalized(self):
        self.assertNotEqual(canonical_hash('record','\u00e9'),canonical_hash('record','e\u0301'))
    def test_context_size_limit(self):
        payload='x'*(1024*1024)
        with self.assertRaises(ValueError): canonical_hash('request',payload)
        self.assertEqual(len(canonical_hash('context',payload)),64)
        with self.assertRaises(ValueError): canonical_hash('context','x'*(10*1024*1024))
    def test_limits(self):
        with self.assertRaises(ValueError): strict_loads('"1234"', max_bytes=5)
        with self.assertRaises(ValueError): strict_loads('['*33+'0'+']'*33)
        self.assertIsInstance(strict_loads('['*32+'0'+']'*32),list)
    def test_domain_and_order(self):
        self.assertEqual(canonical_hash('record', {'b':2,'a':1}),canonical_hash('record',{'a':1,'b':2}))
        self.assertNotEqual(canonical_hash('record',[1,2]),canonical_hash('record',[2,1]))
        self.assertNotEqual(canonical_hash('record',{}),canonical_hash('request',{}))
        with self.assertRaises(ValueError): canonical_hash('unapproved',{})
    def test_body_raw_and_record(self):
        self.assertEqual(body_hash('한글\n'),raw_sha256('한글\n'.encode()))
        self.assertNotEqual(body_hash('a\r\n'),body_hash('a\n'))
        self.assertEqual(record_hash({'x':1,'record_hash':'old'}),canonical_hash('record',{'x':1}))
    def test_request_projection(self):
        a={'trace':{'run_id':'1','request_id':'1','analysis_id':'1','project_id':'p'},'as_of':'1','run_context_id':'r','idempotency_key':'k'}
        b={**a,'trace':{**a['trace'],'run_id':'2'},'idempotency_key':'z'}
        self.assertEqual(request_hash(a),request_hash(b))
        self.assertNotEqual(request_hash(a),request_hash({**a,'as_of':'2'}))
    def test_python_invalid_values(self):
        for value in [float('nan'),float('inf'),9007199254740992, {'x': '\ud800'}, {1:'x'}, (1,2)]:
            with self.subTest(value=repr(value)), self.assertRaises(ValueError): canonical_hash('record',value)
