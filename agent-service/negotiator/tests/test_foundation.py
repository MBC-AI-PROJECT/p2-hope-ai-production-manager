import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from negotiator.foundation import verify_foundation
from negotiator.canonical_hash import canonical_hash,raw_sha256
from context_fixtures import make_context,reseal


class FoundationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        raw=b'{"synthetic":true}'
        (self.root/'source.json').write_bytes(raw)
        entry=dict(reference_id='SYNTH-REF',title='합성 검증 자료',version='test',source_kind='user_supplied',source_uri='https://example.invalid/test',authority_status='candidate',approval_reference_id=None,raw_sha256=raw_sha256(raw),canonical_hash=None,byte_length=len(raw),retrieved_at='2026-12-04T00:00:00Z',local_relative_path='source.json',status='NOT_VERIFIED',required_for=['foundation-test'])
        self.manifest=dict(manifest_id='SYNTH-M',schema_version='negotiator.manifest.v0.2',entries=[entry])
        self.anchor=dict(anchor_id='SYNTH-A',approval_reference_id='SYNTH-TEST-ONLY',approved_manifest_hash=canonical_hash('manifest',self.manifest),pinned_sources=[dict(reference_id='SYNTH-REF',source_uri=entry['source_uri'],raw_sha256=entry['raw_sha256'])],canonicalization_version='jcs-rfc8785.v1')
        self.request,self.bundle,self.run=make_context()
        ref=dict(manifest_id='SYNTH-M',manifest_hash=self.anchor['approved_manifest_hash'],trust_anchor_id='SYNTH-A')
        self.request['reference_manifest']=ref.copy()
        self.bundle['manifest_ref']=ref.copy()
        reseal(self.request,self.bundle)

    def check(self,anchor=True):
        return verify_foundation(json.dumps(self.request),json.dumps(self.bundle),self.run,self.manifest,trusted_anchor=self.anchor if anchor else None,source_root=self.root)

    def test_synthetic_foundation_pass(self):
        self.assertEqual(self.check().status,'PASS')

    def test_no_trusted_anchor_blocks(self):
        self.assertIn('NEG_TRUST_ANCHOR_MISSING',self.check(False).codes)

    def test_raw_and_manifest_tamper_blocks(self):
        (self.root/'source.json').write_bytes(b'{}')
        self.manifest['entries'][0]['raw_sha256']=raw_sha256(b'{}')
        self.manifest['entries'][0]['byte_length']=2
        self.assertEqual(self.check().status,'BLOCKED')

    def test_untrusted_anchor_identifier_blocks(self):
        self.request['reference_manifest']['trust_anchor_id']='ATTACK'
        self.assertEqual(self.check().status,'BLOCKED')

    def test_duplicate_key_parse_blocks_without_trace(self):
        result=verify_foundation('{"trace":1,"trace":2}','{}',self.run,self.manifest,trusted_anchor=self.anchor,source_root=self.root)
        self.assertEqual(result.status,'BLOCKED')
        self.assertIsNone(result.trace)

    def test_network_is_not_used(self):
        from unittest.mock import patch
        with patch('socket.socket',side_effect=AssertionError('외부 연결 금지')) as socket:
            self.assertEqual(self.check().status,'PASS')
            socket.assert_not_called()
