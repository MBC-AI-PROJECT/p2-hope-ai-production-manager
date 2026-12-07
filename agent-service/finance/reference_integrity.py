"""Drive 메타데이터로 고정한 공식 원본의 바이트 무결성."""
import hashlib
import json
from .schema_guard import ROOT, require

EXPECTED = {
 'P2_BE_OpenAPI_20261204_v0.14-candidate.json': (332786,'b36d4c26c9ceb114c58d84c567874668a314f32b9e02144cebce0ff3b6f30710'),
 'P2_BE_OpenAPI_20261204_v0.13-candidate.json': (298705,'2db4eac67e0f6f72320b038ee2802e4896099a7df26d3fa883246bab94fe6573'),
 'P2_BE_Fulfillment_EXPECTED_20261204_v0.1.json': (7295,'d1a788f8f29ebc368d81692bb57d366932fc6999d183599ba536dff760b1e5f8'),
 'P2_BE_Invoice_EXPECTED_20261204_v0.1.json': (6066,'cd21a1c286a685ce3a70da3d0e90039c7dfdf090c3395c21ffc9ad73cd6a80fe'),
 'P2_BE_AgentRun_EXPECTED_20261204_v0.1.json': (7986,'72709bc0783ea9dd955a03839df0d35eaadac62ec6006808a971c2cb54b72e75'),
}


def verify(root=None):
    folder=root or ROOT/'references/official'
    documents={}
    for name,(size,digest) in EXPECTED.items():
        raw=(folder/name).read_bytes()
        require(len(raw)==size and hashlib.sha256(raw).hexdigest()==digest,'REFERENCE_HASH_MISMATCH')
        documents[name]=json.loads(raw)
    newer=documents['P2_BE_OpenAPI_20261204_v0.14-candidate.json']
    older=documents['P2_BE_OpenAPI_20261204_v0.13-candidate.json']
    def ops(doc):
        return {(p,m):v for p,methods in doc['paths'].items() for m,v in methods.items() if m in ('get','post','put','patch','delete','head','options','trace')}
    new,old=ops(newer),ops(older)
    require(len(new)==46 and len(newer['components']['schemas'])==150,'REFERENCE_COUNT_MISMATCH')
    require(all(new.get(k)==v for k,v in old.items()),'EXISTING_OPERATION_CHANGED')
    require(all(newer['components']['schemas'].get(k)==v for k,v in older['components']['schemas'].items()),'EXISTING_SCHEMA_CHANGED')
    return {'files':5,'operations':46,'schemas':150,'changed_existing_operations':0,'changed_existing_schemas':0}
