"""Minimal synchronous offline diagnosis. Not authorization or a business rules engine."""
from copy import deepcopy
from hashlib import sha256
import re
from types import MappingProxyType
from .contracts import check,decode,canonical,ContractError
from .references import load,BACKEND_COMMIT
from .mock_adapter import MockAdapter
from .explanations import explain
from .pins import MANIFEST_SHA256

PROFILES=MappingProxyType({target:("schema","document_binding","evidence",
    "response_binding","backend_integrity") for target in ("EMAIL","ESTIMATE","INVOICE")})
WORKFLOW_TARGETS=frozenset(("PRODUCTION_PLAN","CUSTOMER_RESPONSE","CONTRACT","PAYMENT","DELIVERY"))
ROLES=MappingProxyType({"EMAIL":"Communication","ESTIMATE":"Estimator","INVOICE":"Finance",
    "PRODUCTION_PLAN":"Producer","CUSTOMER_RESPONSE":"Negotiator","CONTRACT":"Human",
    "PAYMENT":"Finance","DELIVERY":"Producer"})
KNOWN_ISSUES=frozenset(("email_payload_missing","unsupported_document_type",
    "estimate_calculation_mismatch","payment_snapshot_stale","estimate_content_hash_mismatch"))

class Runtime:
    """Single-instance bounded cache, no durability or multi-worker guarantees."""
    def __init__(self):
        self._cache={}
        self._unknown={}
        self._ledger=dict(attempted_calls=0,blocked_calls=0,replayed_calls=0,mock_calls=0,
            actual_external_calls=0,approval_requests=0,approval_decisions=0,business_executions=0)
        self._assets=None
        self._reference_error=False
        try:
            self._assets,self._manifest=load()
            self._adapter=MockAdapter(self._assets["references/openapi-v0.13-candidate.json"])
        except (OSError,ValueError,KeyError,TypeError):
            self._reference_error=True

    def _new(self):
        return dict(schema_version="verification-0.1",diagnostic_status="NOT_TESTED",
            verification_target=None,execution_enabled=False,
            backend_validation={"outcome":"NOT_CALLED","response":None},
            human_approval={"status":"UNKNOWN","binding_status":"UNKNOWN","source_kind":"SYNTHETIC"},
            approval_request_eligibility="UNKNOWN",
            gates={"document_validation":"NOT_TESTED","approval_request_eligibility":"UNKNOWN",
                   "human_approval":"NOT_REQUESTED","execution_precheck":"BLOCKED","revalidation":"UNKNOWN"},
            diagnostics=[],recommended_actions=[],handoff_requests=[],
            blocking_reasons=["LIVE_EXECUTION_DISABLED"],verification_checks=[],
            coverage={"required_checks":[],"performed_checks":[],"missing_checks":[]},
            provenance={"mode":"MOCK/SYNTHETIC","backend_commit":BACKEND_COMMIT,
                "source_rule_version":"p2-document-validation-v1",
                "source_rule_version_ref":"backend/api/document_checks.py:16@"+BACKEND_COMMIT,
                "response_rule_version":None,"runtime_rule_version_verified":False,
                "contract_status":"candidate","response_binding_source":None},
            limitations=["No live validation, authorization, approval or execution.",
                "Package pins are integrity controls, not signatures against code modification.",
                "Single-process memory only. Financial engines are not implemented."],
            call_ledger={})

    def _issue(self,result,code,status="FAIL",backend_code=None):
        result["diagnostic_status"]=status
        role=ROLES.get(result["verification_target"],"PM Orchestrator")
        description,action_text,role,path=explain(code,role)
        result["diagnostics"].append(dict(code=code,backend_code=backend_code,
            severity="error" if status=="FAIL" else "review",
            description=description,
            field_path=path,responsible_role=role))
        result["blocking_reasons"].append(code)
        action={"action_type":"REVIEW_RECOMMENDATION","responsible_role":role,
                "code":code,"description":action_text}
        result["recommended_actions"].append(deepcopy(action))
        result["handoff_requests"].append(dict(action,recipient="PM Orchestrator",dispatch=False))
        return result

    def _finish(self,result):
        coverage=result["coverage"]
        if "_v02_checks" in result:
            merged={}
            rank={"PASS":0,"NOT_TESTED":1,"REVIEW_REQUIRED":2,"FAIL":3}
            for item in result.pop("_v02_checks"):
                current=merged.get(item["check_id"])
                if current is None or rank[item["result"]]>rank[current["result"]]:
                    merged[item["check_id"]]=item
            result["verification_checks"]=list(merged.values())
            coverage["performed_checks"]=[x["check_id"] for x in merged.values() if x["performed"]]
        elif not result["provenance"].get("v02_manifest_sha256"):
            result["verification_checks"]=[dict(check_id=x,performed=x in coverage["performed_checks"],
                authority="mock_backend_attestation" if x=="backend_integrity" else "local_diagnostic",
                result="PASS" if x in coverage["performed_checks"] else "NOT_TESTED")
                for x in coverage["required_checks"]]
        coverage["missing_checks"]=[x for x in coverage["required_checks"] if x not in coverage["performed_checks"]]
        known={x["check_id"] for x in result["verification_checks"]}
        for name in coverage["missing_checks"]:
            if name not in known:
                result["verification_checks"].append(dict(check_id=name,performed=False,
                    authority="local_diagnostic",result="NOT_TESTED"))
        if coverage["missing_checks"] and result["diagnostic_status"]=="PASS":
            self._issue(result,"VER_CHECKS_INCOMPLETE","REVIEW_REQUIRED")
            result["approval_request_eligibility"]="UNKNOWN"
            result["gates"]["document_validation"]="REVIEW_REQUIRED"
            result["gates"]["revalidation"]="REQUIRED"
        if result["gates"]["document_validation"]=="NOT_TESTED":
            result["gates"]["document_validation"]=result["diagnostic_status"]
        result["gates"]["approval_request_eligibility"]=result["approval_request_eligibility"]
        result["call_ledger"]=deepcopy(self._ledger)
        return deepcopy(result)

    def verify_case(self,scenario,*,key="run-1"):
        from .multi_target import load_cases
        try:
            case=load_cases()["fixtures/multi_target_v02.json"]["cases"][scenario]
            return self.verify(case["input"],scenario=scenario,key=key)
        except (OSError,KeyError,TypeError,ValueError):
            return self.verify({},scenario=scenario,key=key)

    def verify(self,value,*,scenario="email",key="run-1"):
        self._ledger["attempted_calls"]+=1
        result=self._new()
        try:
            if type(scenario) is not str or not re.fullmatch(r"[a-z0-9_]{1,64}",scenario):
                raise ContractError("scenario")
            if type(key) is not str or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}",key):
                raise ContractError("key")
            data=decode(value)
            fingerprint=sha256(canonical([scenario,data]).encode("utf-8")).hexdigest()
        except (ContractError,RecursionError,TypeError,ValueError):
            self._ledger["blocked_calls"]+=1
            return self._finish(self._issue(result,"VER_INVALID_INPUT"))
        if key in self._cache:
            digest,saved=self._cache[key]
            if digest!=fingerprint:
                self._ledger["blocked_calls"]+=1
                return self._finish(self._issue(result,"VER_IDEMPOTENCY_CONFLICT"))
            result=deepcopy(saved)
            if result["backend_validation"]["outcome"]=="UNKNOWN":
                self._ledger["blocked_calls"]+=1
                result["handoff_requests"]=[]
                return self._finish(result)
            self._ledger["replayed_calls"]+=1
            result["handoff_requests"]=[]
            return self._finish(result)
        if fingerprint in self._unknown:
            self._ledger["blocked_calls"]+=1
            result=deepcopy(self._unknown[fingerprint])
            result["handoff_requests"]=[]
            return self._finish(result)
        if len(self._cache)>=100:
            self._ledger["blocked_calls"]+=1
            return self._finish(self._issue(result,"VER_CAPACITY_EXCEEDED","REVIEW_REQUIRED"))
        result=self._evaluate(data,scenario,result)
        if result["backend_validation"]["outcome"]=="UNKNOWN":
            self._unknown[fingerprint]=deepcopy(result)
        result=self._finish(result)
        self._cache[key]=(fingerprint,deepcopy(result))
        return deepcopy(result)

    def _block(self,result,code,status="FAIL"):
        self._ledger["blocked_calls"]+=1
        return self._issue(result,code,status)

    def _evaluate(self,data,scenario,result):
        if self._reference_error: return self._block(result,"VER_REFERENCE_INTEGRITY")
        try:
            check(data,self._assets["schemas/input.json"])
        except (ContractError,TypeError,KeyError,RecursionError):
            return self._block(result,"VER_INVALID_INPUT")
        result["provenance"].update(fixture_key=scenario,manifest_sha256=MANIFEST_SHA256,
            input_sha256=sha256(canonical(data).encode("utf-8")).hexdigest(),
            request_context={"project_id":data["project_id"],"document_id":data["document_id"],
                "body":{"expected_target_version":data["version"],"content_hash":data["content_hash"]}})
        target=data["target"]
        result["verification_target"]=target
        if scenario.startswith("v2_"):
            from .multi_target import evaluate
            return evaluate(self,data,scenario,result)
        if target not in PROFILES:
            return self._block(result,"VER_WORKFLOW_NOT_IMPLEMENTED" if target in WORKFLOW_TARGETS
                               else "VER_UNSUPPORTED_TARGET",
                               "REVIEW_REQUIRED" if target in WORKFLOW_TARGETS else "FAIL")
        required=list(PROFILES[target])
        result["coverage"]={"required_checks":required,"performed_checks":["schema"],"missing_checks":[]}
        case=self._assets["fixtures/cases.json"]["cases"].get(scenario)
        if case is None: return self._block(result,"VER_UNKNOWN_FIXTURE")
        if case["origin"]!="constructed_mock": return self._block(result,"VER_PROVENANCE_PROMOTION")
        expected=case["input"]
        if any(data[k]!=expected[k] for k in ("target","project_id","document_id","version","content_hash","content")):
            result["gates"]["revalidation"]="REQUIRED"
            return self._block(result,"VER_DOCUMENT_BINDING")
        result["coverage"]["performed_checks"].append("document_binding")
        registry=self._assets["references/registry.json"]
        if data["evidence_ids"]!=expected["evidence_ids"]:
            return self._block(result,"VER_EVIDENCE_UNVERIFIED","REVIEW_REQUIRED")
        for source_id in data["evidence_ids"]:
            ref=registry.get(source_id)
            if not ref or ref["project_id"]!=data["project_id"] or ref["review_scope"]!="mock_only":
                return self._block(result,"VER_EVIDENCE_UNVERIFIED","REVIEW_REQUIRED")
            if (ref["chunk_source_id"]!=source_id or not ref["chunk_id"]
                    or sha256(ref["text"].encode("utf-8")).hexdigest()!=ref["chunk_hash"]
                    or sha256(ref["source_text"].encode("utf-8")).hexdigest()!=ref["source_hash"]):
                return self._block(result,"VER_EVIDENCE_HASH")
        result["coverage"]["performed_checks"].append("evidence")
        request={"expected_target_version":data["version"],"content_hash":data["content_hash"]}
        self._ledger["mock_calls"]+=1
        try:
            status,response=self._adapter.validate(request,case)
        except TimeoutError:
            result["backend_validation"]["outcome"]="UNKNOWN"
            return self._issue(result,"VER_OUTCOME_UNKNOWN","REVIEW_REQUIRED")
        except ContractError:
            return self._issue(result,"VER_REQUEST_BINDING")
        result["backend_validation"]={"outcome":"MOCK_RESPONSE","http_status":status,"response":response}
        try:
            self._adapter.check_response(status,response)
        except (ContractError,KeyError,TypeError,ValueError):
            result["backend_validation"]["outcome"]="INVALID_RESPONSE"
            return self._issue(result,"VER_RESPONSE_INVALID")
        if status!=200:
            return self._issue(result,"VER_BACKEND_HTTP_ERROR",backend_code=response["error"]["code"])
        if response["data"]["result"]=="failed":
            result["approval_request_eligibility"]="INELIGIBLE"
            for issue in response["data"]["errors"]:
                self._issue(result,"VER_BACKEND_VALIDATION_FAILED" if issue["code"] in KNOWN_ISSUES
                            else "VER_UNKNOWN_BACKEND_CODE",backend_code=issue["code"])
            return result
        binding=case["binding"]
        if binding is None:
            return self._issue(result,"VER_BINDING_MISSING","REVIEW_REQUIRED")
        expected_binding=dict(project_id=data["project_id"],document_id=data["document_id"],
            version=data["version"],content_hash=data["content_hash"],
            validation_id=response["data"]["validation_id"])
        if binding!=expected_binding:
            result["approval_request_eligibility"]="INELIGIBLE"
            return self._issue(result,"VER_VALIDATION_BINDING")
        result["provenance"]["response_binding_source"]="pinned_fixture_manifest_sidecar"
        result["provenance"]["validation_binding_mode"]=case["validation_binding_mode"]
        result["coverage"]["performed_checks"].append("response_binding")
        if "backend_integrity" in case["backend_checks"]:
            result["coverage"]["performed_checks"].append("backend_integrity")
        if set(required)-set(result["coverage"]["performed_checks"]):
            return self._issue(result,"VER_CHECKS_INCOMPLETE","REVIEW_REQUIRED")
        result["diagnostic_status"]="PASS"
        result["gates"]["document_validation"]="PASS"
        result["gates"]["revalidation"]="NOT_REQUIRED_FOR_FIXED_FIXTURE"
        result["approval_request_eligibility"]="ELIGIBLE"
        approval=case["approval"]
        if approval is None:
            result["human_approval"]={"status":"ABSENT","binding_status":"NOT_APPLICABLE","source_kind":"SYNTHETIC"}
            result["blocking_reasons"].append("HUMAN_APPROVAL_REQUIRED")
        else:
            valid=all(approval.get(k)==v for k,v in expected_binding.items())
            valid=valid and approval.get("decision")=="approved" and approval.get("actor_kind")=="human_fixture"
            result["human_approval"]={"status":"APPROVED" if valid else "UNKNOWN",
                "binding_status":"MATCHED_SYNTHETIC" if valid else "INVALID_BINDING","source_kind":"SYNTHETIC"}
            if not valid:
                result["approval_request_eligibility"]="INELIGIBLE"
                return self._issue(result,"VER_APPROVAL_BINDING")
            result["gates"]["human_approval"]="MATCHED_SYNTHETIC"
            result["approval_request_eligibility"]="INELIGIBLE"
        return result
