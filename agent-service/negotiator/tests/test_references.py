import tempfile
import unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from negotiator.canonical_hash import canonical_hash,raw_sha256
from negotiator.references import verify_references,ReferenceVerificationError

class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name); raw=b'{"synthetic":true}'
        (self.root/'source.json').write_bytes(raw)
        entry={'reference_id':'synthetic-source','title':'Synthetic only','version':'candidate','source_kind':'user_supplied','source_uri':'https://example.invalid/synthetic','authority_status':'candidate','approval_reference_id':None,'raw_sha256':raw_sha256(raw),'canonical_hash':None,'byte_length':len(raw),'retrieved_at':'2026-12-04T00:00:00Z','local_relative_path':'source.json','status':'NOT_VERIFIED','required_for':['synthetic-test']}
        self.manifest={'manifest_id':'synthetic-manifest','schema_version':'negotiator.manifest.v0.2','entries':[entry]}
        self.anchor={'anchor_id':'synthetic-anchor','approval_reference_id':'synthetic-test-approval-not-operational','approved_manifest_hash':canonical_hash('manifest',self.manifest),'pinned_sources':[{'reference_id':entry['reference_id'],'source_uri':entry['source_uri'],'raw_sha256':entry['raw_sha256']}],'canonicalization_version':'jcs-rfc8785.v1'}
    def verify(self): return verify_references(self.manifest,trusted_anchor=self.anchor,source_root=self.root)
    def repin(self): self.anchor['approved_manifest_hash']=canonical_hash('manifest',self.manifest)
    def test_synthetic_integrity_not_authority(self):
        result=self.verify()
        self.assertEqual(result['status'],'VERIFIED')
        self.assertEqual(result['entries'][0]['authority_status'],'candidate')
        self.assertEqual(self.manifest['entries'][0]['status'],'NOT_VERIFIED')
    def test_missing_anchor(self):
        with self.assertRaises(ReferenceVerificationError): verify_references(self.manifest,trusted_anchor=None,source_root=self.root)
    def test_tampered_raw(self):
        (self.root/'source.json').write_bytes(b'{}')
        with self.assertRaises(ReferenceVerificationError): self.verify()
    def test_joint_tampering(self):
        raw=b'{}'; (self.root/'source.json').write_bytes(raw)
        self.manifest['entries'][0]['raw_sha256']=raw_sha256(raw)
        self.manifest['entries'][0]['byte_length']=len(raw)
        with self.assertRaises(ReferenceVerificationError): self.verify()
    def test_missing(self):
        (self.root/'source.json').unlink()
        with self.assertRaises(ReferenceVerificationError): self.verify()
    def test_path_escape(self):
        for path in ['../outside','C:/outside','/outside','..\\outside','source.json:stream']:
            self.manifest['entries'][0]['local_relative_path']=path; self.repin()
            with self.subTest(path=path),self.assertRaises(ReferenceVerificationError): self.verify()
    def test_external_pin_mismatch(self):
        self.anchor['pinned_sources'][0]['raw_sha256']='0'*64
        with self.assertRaises(ReferenceVerificationError): self.verify()
    def test_schema_and_duplicates(self):
        self.manifest['entries'].append(dict(self.manifest['entries'][0])); self.repin()
        with self.assertRaises(ReferenceVerificationError): self.verify()
    def test_source_uri_mismatch(self):
        self.anchor['pinned_sources'][0]['source_uri']='https://example.invalid/other'
        with self.assertRaises(ReferenceVerificationError): self.verify()
