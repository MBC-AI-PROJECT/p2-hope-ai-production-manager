import unittest
from negotiator.schema_validation import validate, SchemaError

class SchemaTests(unittest.TestCase):
    def test_count(self):
        validate('TypedValue', {'kind':'count','value':3,'unit':'days'})
        for v in (3.5, True, -1, 100001, float('nan'), float('inf')):
            with self.assertRaises(SchemaError):
                validate('TypedValue', {'kind':'count','value':v,'unit':'days'})
    def test_strict(self):
        validate('TypedValue', {'kind':'unlimited','unit':'rounds'})
        for v in ({'kind':'unlimited'}, {'kind':'unlimited','unit':'rounds','value':0}, {'kind':'date','value':'2026-02-30'}, {'kind':'text','value':'   '}, {'kind':'text','value':'a\0b'}):
            with self.assertRaises(SchemaError): validate('TypedValue', v)
    def test_unknown(self):
        with self.assertRaises(SchemaError): validate('missing', {})



class ConditionalSchemaTests(unittest.TestCase):
    def setUp(self):
        self.h='a'*64
        self.t='2026-12-04T12:00:00+09:00'
        self.link={'ref_id':'r1','record_hash':self.h,'pointer':''}
        self.doc={'target_type':'EMAIL','document_version_id':'d1','target_id':'e1','target_version':1,'content_hash':self.h}
    def test_response_branches(self):
        value={'kind':'message','email_id':'e1','source_message_id':'m1','body':'synthetic','body_hash':self.h,'received_at':self.t,'observation_ref':None,'reply_evidence_ref':None,'referenced_estimate':None}
        validate('ResponseInput',value)
        for field in ('email_id','source_message_id','body','body_hash','received_at'):
            with self.subTest(field=field), self.assertRaises(SchemaError):validate('ResponseInput',{**value,field:None})
        value.update(kind='absence_observation',email_id=None,source_message_id=None,body=None,body_hash=None,received_at=None,observation_ref=self.link)
        validate('ResponseInput',value)
        with self.assertRaises(SchemaError):validate('ResponseInput',{**value,'body':'not absent'})
    def test_conditions(self):
        value={'condition_id':'c1','response_event_id':'event1','text':'synthetic condition','status':'open','opened_at':self.t,'resolved_at':None,'resolution_refs':[]}
        validate('ConditionRecord',value)
        with self.assertRaises(SchemaError):validate('ConditionRecord',{**value,'resolved_at':self.t})
        with self.assertRaises(SchemaError):validate('ConditionRecord',{**value,'status':'resolved'})
        validate('ConditionRecord',{**value,'status':'resolved','resolved_at':self.t,'resolution_refs':[self.link]})
    def test_approval(self):
        value={'approval_id':'a1','target':self.doc,'validation_ref':self.link,'status':'pending','decided_by':None,'decided_at':None,'source_approval_ref':self.link}
        validate('ApprovalProof',value)
        with self.assertRaises(SchemaError):validate('ApprovalProof',{**value,'status':'approved'})
        validate('ApprovalProof',{**value,'status':'approved','decided_by':'human1','decided_at':self.t})
    def test_pointer_and_time(self):
        for pointer in ('','/a~1b/~0','/한글'):
            validate('RecordLink',{**self.link,'pointer':pointer})
        for pointer in ('a','/~2','/~'):
            with self.assertRaises(SchemaError):validate('RecordLink',{**self.link,'pointer':pointer})
        with self.assertRaises(SchemaError):validate('TIME','2026-12-04T12:00:00')
    def test_policy(self):
        p={'policy_id':'p1','version':1,'policy_type':'discount','status':'unresolved','effective_from':None,'effective_to':None,'approval_reference_id':None,'text':'undetermined','manifest_reference_id':'ref1'}
        validate('Policy',p)
        with self.assertRaises(SchemaError):validate('Policy',{**p,'status':'approved'})
    def test_supporting_envelope(self):
        p={'ref_id':'r1','project_id':'p1','kind':'response_order','origin':'synthetic_fixture','source_refs':[],'record_hash':self.h,'data':{'as_of':self.t,'completeness':'complete','events':[]}}
        validate('supporting-record',p)
        with self.assertRaises(SchemaError):validate('supporting-record',{**p,'data':{**p['data'],'arbitrary':True}})
        with self.assertRaises(SchemaError):validate('supporting-record',{**p,'kind':'human_review'})

class BackendSchemaTests(unittest.TestCase):
    def setUp(self):
        from pathlib import Path
        self.path=Path(__file__).resolve().parents[1]/'references'/'P2_BE_OpenAPI_20261204_v0.12-candidate.json'
        self.payload={'data':{'matches':[{'chunk_id':'c1','source_id':'s1','text':'synthetic','uri':'urn:synthetic','score':0.875}],'needs_review':False},'meta':{'request_id':'r1'}}
    def test_decimal_official_and_extra(self):
        from negotiator.schema_validation import validate_backend
        validate_backend('B12',self.payload,openapi_path=self.path)
        validate_backend('B12',{**self.payload,'official_unspecified_extra':True},openapi_path=self.path)
        for score in (1.001,float('nan'),float('inf')):
            self.payload['data']['matches'][0]['score']=score
            with self.assertRaises(SchemaError):validate_backend('B12',self.payload,openapi_path=self.path)
    def test_record_response_schema_mapping(self):
        rec={'ref_id':'r1','project_id':'p1','origin':'synthetic_fixture','operation_id':'B12','response_schema':'#/components/schemas/Success_SearchResponse_','captured_at':'2026-12-04T00:00:00Z','payload':self.payload,'payload_canonical_hash':'a'*64}
        validate('BackendRecord',rec,openapi_path=self.path)
        with self.assertRaises(SchemaError):validate('BackendRecord',{**rec,'response_schema':'#/components/schemas/Success_ProjectDetail_'},openapi_path=self.path)
    def test_all_pinned_schemas(self):
        import json
        from jsonschema import Draft202012Validator
        doc=json.loads(self.path.read_text(encoding='utf-8'))
        for name,schema in doc['components']['schemas'].items():
            with self.subTest(schema=name):Draft202012Validator.check_schema(schema)
    def test_unapproved_or_remote_contract(self):
        import tempfile
        from pathlib import Path
        from negotiator.schema_validation import validate_backend
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'foreign.json'
            path.write_text('{"$ref":"https://example.invalid/schema"}',encoding='utf-8')
            with self.assertRaises(SchemaError):validate_backend('B12',self.payload,openapi_path=path)
        with self.assertRaises(SchemaError):validate_backend('B22',self.payload,openapi_path=self.path)

class ContractStructureTests(unittest.TestCase):
    def test_all_internal_objects_are_closed_and_required(self):
        import json
        from pathlib import Path
        from jsonschema import Draft202012Validator
        root=Path(__file__).resolve().parents[1]/'schemas'
        for path in root.glob('*.schema.json'):
            schema=json.loads(path.read_text(encoding='utf-8'))
            Draft202012Validator.check_schema(schema)
            def walk(s):
                if isinstance(s,dict):
                    if s.get('type')=='object':
                        self.assertIs(s.get('additionalProperties'),False)
                        self.assertEqual(set(s.get('properties',{})),set(s.get('required',[])))
                    for v in s.values():walk(v)
                elif isinstance(s,list):
                    for v in s:walk(v)
            walk(schema)
    def test_identifier_newline_and_reference_duplicates(self):
        with self.assertRaises(SchemaError):validate('ID','id\n')
        link={'ref_id':'r','record_hash':'a'*64,'pointer':''}
        p={'response_type':'question','completeness':'complete','rule_ids':['rule'],'rationale':'synthetic','source_refs':[link,link],'unresolved_condition_ids':[],'is_approval_evidence':False}
        with self.assertRaises(SchemaError):validate('Classification',p)
    def test_original_identifiers_all_or_none(self):
        p={'ruleset_version':'r','prompt_version':'p','adapter_version':'a','context_bundle_hash':None,'reference_manifest_hash':None,'analysis_as_of':'2026-12-04T00:00:00Z','original_run_id':None,'original_request_id':None,'original_analysis_id':None,'source_refs':[]}
        validate('Provenance',p)
        with self.assertRaises(SchemaError):validate('Provenance',{**p,'original_run_id':'old'})
    def test_text_limits_and_nullable_required(self):
        with self.assertRaises(SchemaError):validate('TypedValue',{'kind':'text','value':'x'*2001})
        with self.assertRaises(SchemaError):validate('ResponseEventRef',{'response_event_id':'e','observed_at':'2026-12-04T00:00:00Z'})

class ExplicitFormatTests(unittest.TestCase):
    def test_calendar_and_offsets(self):
        validate('DATE','2024-02-29')
        for value in ('2026-02-29','2026-13-01','2026-1-01','20260101'):
            with self.assertRaises(SchemaError): validate('DATE',value)
        for value in ('2026-12-04T12:00:00+01:60','2026-12-04T12:00:00+24:00','2026-02-30T12:00:00Z'):
            with self.assertRaises(SchemaError): validate('TIME',value)
    def test_json_schema_mathematical_integer(self):
        validate('TypedValue',{'kind':'count','value':1.0,'unit':'days'})
        with self.assertRaises(SchemaError): validate('TypedValue',{'kind':'count','value':1.1,'unit':'days'})

if __name__ == '__main__': unittest.main()
