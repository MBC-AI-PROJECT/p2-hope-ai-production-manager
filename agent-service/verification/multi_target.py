"""Pinned multi-target diagnostics. No financial engine, live adapter or dispatcher."""
from copy import deepcopy
from hashlib import sha256
from types import MappingProxyType
from .references import ROOT,BACKEND_COMMIT
from .pins_v02 import MANIFEST_SHA256
from .contracts import decode,check,ContractError

ROLES={"EMAIL":"Communication","ESTIMATE":"Estimator","PRODUCTION_PLAN":"Producer",
       "CUSTOMER_RESPONSE":"Negotiator","CONTRACT":"Human","PAYMENT":"Finance",
       "DELIVERY":"Producer","INVOICE":"Finance"}
COMMON=("source","validation","approval_pages")
PROFILES=MappingProxyType({
 "EMAIL":COMMON+("email_scope","estimate_link","claims"),
 "ESTIMATE":COMMON+("plan_link","rates","resources","policies","costs","amount_reference"),
 "PRODUCTION_PLAN":COMMON+("plan_link","human_review","b29","conditions","cost_review","availability"),
 "CUSTOMER_RESPONSE":COMMON+("customer_type","estimate_link","dispatch","internal_approval","conditions","contract_duplicate"),
 "CONTRACT":COMMON+("contract_link","internal_approval"),
 "PAYMENT":COMMON+("contract_link","payments"),
 "DELIVERY":COMMON+("contract_link","delivery"),
 "INVOICE":COMMON+("contract_link","payments","delivery","snapshot","invoice_duplicate")})
def load_cases():
    raw=(ROOT/"references/manifest_v02.json").read_bytes()
    if sha256(raw).hexdigest()!=MANIFEST_SHA256:raise ContractError("v02_manifest_integrity")
    manifest=decode(raw.decode())
    assets={}
    for entry in manifest["files"]:
        path=(ROOT/entry["path"]).resolve()
        if not path.is_relative_to(ROOT):raise ContractError("reference_path")
        raw=path.read_bytes()
        if sha256(raw).hexdigest()!=entry["sha256"]:raise ContractError("v02_reference_integrity")
        assets[entry["path"]]=decode(raw.decode(),max_bytes=4194304)
    from .pins_hardening import FIXTURE_SHA256
    raw=(ROOT/"fixtures/hardening_v03.json").read_bytes()
    if sha256(raw).hexdigest()!=FIXTURE_SHA256:raise ContractError("hardening_integrity")
    extra=decode(raw.decode(),max_bytes=4194304)
    existing=assets["fixtures/multi_target_v02.json"]["cases"]
    if existing.keys() & extra["cases"].keys():raise ContractError("fixture_collision")
    existing.update(extra["cases"])
    from .pins_t18 import MANIFEST_SHA256 as T18_SHA256
    raw=(ROOT/"references/manifest_t18.json").read_bytes()
    if sha256(raw).hexdigest()!=T18_SHA256:raise ContractError("t18_manifest_integrity")
    t18=decode(raw.decode())
    assets["_t18_manifest"]=t18
    for entry in t18["files"]:
        path=(ROOT/entry["path"]).resolve()
        if not path.is_relative_to(ROOT):raise ContractError("reference_path")
        raw=path.read_bytes()
        if sha256(raw).hexdigest()!=entry["sha256"]:raise ContractError("t18_integrity")
        assets[entry["path"]]=decode(raw.decode(),max_bytes=4194304)
    extra=assets["fixtures/t18_closure.json"]["cases"]
    if existing.keys() & extra.keys():raise ContractError("fixture_collision")
    existing.update(extra)
    return assets

def pages_complete(pages,project):
    """Bounded synthetic B21 pages; never reconstruct validation details."""
    if type(pages) is not dict or type(pages.get("records")) is not dict:return False,[]
    cursor=pages.get("start");seen=set();items=[]
    if not cursor or pages.get("scope")!=project:return False,[]
    for _ in range(4):
        if type(cursor) is not str or cursor in seen:return False,[]
        seen.add(cursor)
        page=pages.get("records",{}).get(cursor)
        if type(page) is not dict or page.get("scope")!=project or type(page.get("items")) is not list:return False,[]
        if any(type(item) is not dict or item.get("project_id")!=project for item in page["items"]):return False,[]
        items.extend(page["items"]);cursor=page.get("next")
        if cursor is None:return True,items
    return False,[]

def evaluate(runtime,data,scenario,result):
    try:
        assets=load_cases()
        case=assets["fixtures/multi_target_v02.json"]["cases"].get(scenario)
        ref=assets["references/diagnostic_reference_v02.json"]
        if case is None:return runtime._block(result,"VER_UNKNOWN_FIXTURE")
        if case["origin"]!="constructed_mock":return runtime._block(result,"VER_PROVENANCE_PROMOTION")
        target=data["target"]
        required=list(PROFILES.get(target,()))
        if target in ("EMAIL","ESTIMATE","INVOICE"):
            required+=["response_binding","backend_validation"]
        checks=[]
        result["coverage"]={"required_checks":required,"performed_checks":[],"missing_checks":required[:]}
        result["_v02_checks"]=checks
        if data!=case["input"]:
            result["gates"]["revalidation"]="REQUIRED"
            return runtime._block(result,"VER_DOCUMENT_BINDING")
        if scenario.startswith("v2_h_"):
            from .pins_hardening import FIXTURE_SHA256
            result["provenance"]["hardening_fixture_sha256"]=FIXTURE_SHA256
        f=case["facts"];target=data["target"]
        if target not in PROFILES:return runtime._block(result,"VER_UNSUPPORTED_TARGET")
        result["diagnostic_status"]="PASS"
        result["provenance"].update(v02_manifest_sha256=MANIFEST_SHA256,
            evidence_refs=list(data["evidence_ids"]),target_reference={
                k:data[k] for k in ("project_id","document_id","version","content_hash")},
            sidecar_authority="PINNED_SYNTHETIC_NOT_LIVE")
        def record(name,ok,code,status="REVIEW_REQUIRED",detail=None,role=None,backend_code=None):
            checks.append(dict(check_id=name,performed=True,authority="synthetic_diagnostic",
                               result="PASS" if ok else status))
            if ok:return
            result["diagnostics"].append(dict(code=code,backend_code=backend_code,
                severity="error" if status=="FAIL" else "review",
                description=detail or ("Fixed synthetic reference mismatch: "+name),
                field_path="facts."+name,responsible_role=role or ROLES[target]))
            result["blocking_reasons"].append(code)
            action=dict(action_type="REVIEW_RECOMMENDATION",code=code,
                        responsible_role=role or ROLES[target],
                        description="Review the linked evidence and obtain fresh human review: "+name)
            result["recommended_actions"].append(deepcopy(action))
            result["handoff_requests"].append(dict(action,recipient="PM Orchestrator",dispatch=False))
            if result["diagnostic_status"]!="FAIL":result["diagnostic_status"]=status
        # Evidence is data in a pinned synthetic registry, not a caller trust label.
        registry=case["registry"]
        evidence_ok=bool(data["evidence_ids"])
        record("source",evidence_ok,"VER_EVIDENCE_MISSING")
        for sid in data["evidence_ids"]:
            source=registry.get(sid)
            if not source:
                record("source",False,"VER_SOURCE_UNKNOWN");continue
            record("source",source["project_id"]==data["project_id"],"VER_SOURCE_SCOPE","FAIL")
            record("source",sha256(source["source_text"].encode()).hexdigest()==source["source_hash"],"VER_SOURCE_HASH","FAIL")
            record("source",bool(source["chunk_id"]) and source["chunk_source_id"]==sid and
                sha256(source["chunk_text"].encode()).hexdigest()==source["chunk_hash"],"VER_CHUNK_HASH","FAIL")
            record("source",source["review_scope"]=="mock_only","VER_SOURCE_REVIEW")
            record("source",f["claim"]==source["claim"],"VER_CLAIM_CONFLICT","FAIL" if any(k in source["claim"] and source["claim"][k]!=v for k,v in f["claim"].items()) else "REVIEW_REQUIRED")
        record("validation",f["validation_version"]==data["version"] and
               f["validation_hash"]==data["content_hash"],"VER_STALE_VALIDATION")
        record("validation",f["backend_commit"]==BACKEND_COMMIT,"VER_REFERENCE_COMMIT")
        complete,items=pages_complete(f["pages"],data["project_id"])
        record("approval_pages",complete,"VER_APPROVAL_LIST_INCOMPLETE")
        record("approval_pages",not items,"VER_APPROVAL_ROWS_UNRESOLVED")
        result["human_approval"]={"status":"ABSENT" if complete and not items else "UNKNOWN",
            "binding_status":"NOT_APPLICABLE" if complete else "UNKNOWN","source_kind":"SYNTHETIC"}
        if target in ("EMAIL","ESTIMATE","PRODUCTION_PLAN"):
            plan_ok=all(f[k]==ref[k] for k in ("revision","snapshot","plan_version","plan_hash","selected_option"))
            if target!="EMAIL":record("plan_link",plan_ok,"VER_PLAN_BINDING")
        if target=="EMAIL":
            record("email_scope",f["recipients"]==ref["recipients"]==f["email_approval"]["recipients"] and
                f["email_body"]==ref["email_body"]==f["email_approval"]["body"],"VER_EMAIL_APPROVAL_SCOPE")
            record("estimate_link",f["estimate_version"]==ref["estimate_version"] and
                f["estimate_hash"]==ref["estimate_hash"],"VER_ESTIMATE_BINDING")
            record("claims",f["claim"]==ref["claim"],"VER_PROMISE_UNSUPPORTED")
        if target=="ESTIMATE":
            record("rates",set(f["rate_refs"])==set(ref["rates"]),"VER_RATE_MISSING")
            if "resource_reference_id" not in case:
                record("resources",f["resources"]==ref["resources"],"VER_RESOURCE_BINDING","FAIL")
            else:
                schedule=assets["references/equipment_t18.json"].get(case["resource_reference_id"])
                trusted=bool(schedule) and all(schedule.get(k)==v for k,v in
                    {"project_id":data["project_id"],"plan_version":f["plan_version"],
                     "plan_hash":f["plan_hash"]}.items())
                if trusted and schedule["resources"]["camera"]["days"]>schedule["shooting_days"]:
                    expected_approval={"actor_kind":"human_fixture","scope":"preparation_return",
                        "plan_hash":f["plan_hash"],"equipment":"camera",
                        "rental_days":schedule["resources"]["camera"]["days"],
                        "quantity":schedule["resources"]["camera"]["quantity"]}
                    trusted=schedule["conditions_approval"]==expected_approval
                record("resources",trusted,"VER_RESOURCE_REFERENCE_MISSING")
                if trusted:
                    record("resources",f["resources"]==schedule["resources"],"VER_RESOURCE_BINDING","FAIL")
                result["provenance"]["equipment_reference_id"]=case["resource_reference_id"]
                result["provenance"]["equipment_reference_sha256"]=next(
                    x["sha256"] for x in assets["_t18_manifest"]["files"]
                    if x["path"]=="references/equipment_t18.json")
                from .pins_t18 import MANIFEST_SHA256 as T18_SHA256
                result["provenance"]["t18_manifest_sha256"]=T18_SHA256
            record("policies",f["policies"]==ref["policies"],"VER_POLICY_UNRESOLVED")
            record("costs",set(f["costs"])==set(ref["required_costs"]),"VER_COST_COVERAGE")
            record("amount_reference",type(f["backend_amount"]) is int and
                f["backend_amount"]==ref["expected_amount"],"VER_AMOUNT_REFERENCE","FAIL")
        if target=="PRODUCTION_PLAN":
            review={"actor":"human_fixture","scope":"plan","version":ref["plan_version"],"hash":ref["plan_hash"]}
            record("human_review",f["human_review"]==review,"VER_HUMAN_REVIEW")
            expected={"revision":ref["revision"],"snapshot":ref["snapshot"],
                      "version":ref["plan_version"],"hash":ref["plan_hash"]}
            record("b29",f["b29_request"]==expected and
                f["b29_result"]==dict(expected,status="success"),"VER_B29_BINDING")
            record("conditions",not f["unresolved"],"VER_CONDITIONS_UNRESOLVED")
            record("cost_review",f["cost_review"]=="reviewed_fixture","VER_COST_REVIEW")
            record("availability",f["availability"]=="reviewed_fixture","VER_AVAILABILITY_REVIEW")
        if target=="CUSTOMER_RESPONSE":
            record("estimate_link",f["estimate_version"]==ref["estimate_version"] and
                f["estimate_hash"]==ref["estimate_hash"],"VER_ESTIMATE_BINDING")
            record("customer_type",f["customer_type"]=="explicit_acceptance","VER_CUSTOMER_REVIEW",
                detail="Customer response requires review: "+f["customer_type"])
            dispatch={"project_id":data["project_id"],"email_id":"DOC-EMAIL-001",
                      "estimate_version":ref["estimate_version"],"estimate_hash":ref["estimate_hash"]}
            record("dispatch",f["dispatch"]==dispatch,"VER_DISPATCH_MISSING")
            record("conditions",not f["unresolved"],"VER_CONDITIONS_UNRESOLVED",
                   detail="Unresolved: "+", ".join(f["unresolved"]))
            record("contract_duplicate",f["contract_key"] not in f["existing_contract_keys"],
                   "VER_CONTRACT_DUPLICATE","FAIL",role="PM Orchestrator")
        if target in ("CUSTOMER_RESPONSE","CONTRACT"):
            record("internal_approval",f["internal_approval"]=={
                "kind":"human_fixture","estimate_version":ref["estimate_version"],
                "estimate_hash":ref["estimate_hash"]},"VER_INTERNAL_APPROVAL",role="Human")
        if target in ("CONTRACT","PAYMENT","DELIVERY","INVOICE"):
            record("contract_link",all(f[k]==ref[k] for k in
                ("contract_id","contract_total","payment_terms","estimate_version","estimate_hash")),
                "VER_CONTRACT_BINDING","FAIL")
        if target in ("PAYMENT","INVOICE"):
            payments=f["payments"];ids=[p["id"] for p in payments];refs=[p["reference"] for p in payments]
            record("payments",all(p["contract_id"]==ref["contract_id"] for p in payments),
                   "VER_CONTRACT_BINDING","FAIL")
            record("payments",len(ids)==len(set(ids)) and len(refs)==len(set(refs)),
                   "VER_PAYMENT_REFERENCE","FAIL")
            record("payments",all(p["status"]=="confirmed" for p in payments) and
                (bool(payments) or not f["advance_required"]),"VER_PAYMENT_UNCONFIRMED")
            record("payments",len(f["deductions"])==len(set(f["deductions"])) and
                set(f["deductions"]).issubset(ids),"VER_PAYMENT_DUPLICATE","FAIL")
        if target in ("DELIVERY","INVOICE"):
            record("delivery",f["delivery"]=={"completed":True,"approval":"human_fixture",
                   "contract_id":ref["contract_id"]},"VER_DELIVERY_APPROVAL")
        if target=="INVOICE":
            approved=f["invoice_stage"]=="approved"
            # Current payments do not invalidate an already approved immutable invoice.
            expected_snapshot=f.get("approved_snapshot") if approved else ref["payment_snapshot"]
            record("snapshot",f["payment_snapshot"]==expected_snapshot,"VER_PAYMENT_SNAPSHOT")
            record("invoice_duplicate",f["invoice_key"] not in f["existing_invoice_keys"],
                   "VER_INVOICE_DUPLICATE","FAIL")
        result["coverage"]={"required_checks":required,
                            "performed_checks":list(dict.fromkeys(c["check_id"] for c in checks)),
                            "missing_checks":[]}
        result["_v02_checks"]=checks
        if "legacy_handlers" in f and target not in f["legacy_handlers"]:
            record("legacy_support",False,"VER_LEGACY_UNSUPPORTED","FAIL")
        elif "b18" in case:
            b=case["b18"]
            runtime._ledger["mock_calls"]+=1
            try:
                status,response=runtime._adapter.validate(
                    {"expected_target_version":data["version"],"content_hash":data["content_hash"]},b)
            except TimeoutError:
                result["backend_validation"]["outcome"]="UNKNOWN"
                return runtime._issue(result,"VER_OUTCOME_UNKNOWN","REVIEW_REQUIRED")
            result["backend_validation"]={"outcome":"MOCK_RESPONSE","http_status":status,"response":response}
            try:
                runtime._adapter.check_response(status,response)
            except (ContractError,KeyError,TypeError,ValueError):
                result["backend_validation"]["outcome"]="INVALID_RESPONSE"
                return runtime._issue(result,"VER_RESPONSE_INVALID")
            if status!=200:
                record("backend_validation",False,"VER_BACKEND_HTTP_ERROR","FAIL",
                       role="Backend",backend_code=response["error"]["code"])
                result["gates"]["revalidation"]="REQUIRED"
                return result
            binding=dict(project_id=data["project_id"],document_id=data["document_id"],
                         version=data["version"],content_hash=data["content_hash"],
                         validation_id=response["data"]["validation_id"])
            record("response_binding",b["binding"]==binding,"VER_VALIDATION_BINDING","FAIL")
            if response["data"]["result"]=="failed":
                for error in response["data"]["errors"]:
                    record("backend_validation",False,"VER_BACKEND_VALIDATION_FAILED","FAIL",
                           backend_code=error["code"])
            else:
                record("backend_validation",True,"VER_BACKEND_VALIDATION_FAILED")
            if b["approval"] is not None:
                valid=all(b["approval"].get(k)==v for k,v in binding.items()) and b["approval"].get("actor_kind")=="human_fixture" and b["approval"].get("decision")=="approved"
                record("human_approval",valid,"VER_APPROVAL_BINDING","FAIL")
                if valid and complete:
                    result["human_approval"]={"status":"APPROVED","binding_status":"MATCHED_SYNTHETIC","source_kind":"SYNTHETIC"}
                    result["gates"]["human_approval"]="MATCHED_SYNTHETIC"
                    result["provenance"]["validation_binding_mode"]=b["validation_binding_mode"]
        if "pending_response" in case:
            check(case["pending_response"],{"$ref":"#/components/schemas/Success_ApprovalRequested_"},
                  runtime._assets["references/openapi-v0.13-candidate.json"])
            result["provenance"]["b19_contract_fixture"]=deepcopy(case["pending_response"])
            result["gates"]["human_approval"]="PENDING_SYNTHETIC"
        result["gates"]["document_validation"]=result["diagnostic_status"]
        result["gates"]["revalidation"]="NOT_REQUIRED_FOR_FIXED_FIXTURE" if result["diagnostic_status"]=="PASS" else "REQUIRED"
        result["approval_request_eligibility"]="INELIGIBLE" if result["diagnostic_status"]!="PASS" or result["human_approval"]["status"]=="APPROVED" else "UNKNOWN"
        result["limitations"].append("Workflow diagnostics and fixed amount comparisons are SYNTHETIC, not official validation.")
        return result
    except (OSError,KeyError,TypeError,ValueError,ContractError):
        return runtime._block(result,"VER_REFERENCE_INTEGRITY")

def handoff(result):
    return deepcopy(dict(
        verification_target=result["verification_target"],
        target_reference=result["provenance"].get("target_reference",result["provenance"].get("request_context")),
        backend_validation_result=result["backend_validation"],
        diagnostic_status=result["diagnostic_status"],human_approval_status=result["human_approval"],
        provenance=result["provenance"],verification_checks=result["verification_checks"],
        issues=result["diagnostics"],evidence_refs=result["provenance"].get("evidence_refs",[]),
        blocking_reasons=result["blocking_reasons"],
        responsible_role_candidates=(list(dict.fromkeys(x["responsible_role"] for x in result["diagnostics"]))
                                     or [ROLES.get(result["verification_target"],"PM Orchestrator"),"Human"]),
        recommended_actions=result["recommended_actions"],
        coverage=result["coverage"],missing_checks=result["coverage"]["missing_checks"],
        revalidation_required=(True if result["gates"]["revalidation"]=="REQUIRED" else
            False if result["gates"]["revalidation"]=="NOT_REQUIRED_FOR_FIXED_FIXTURE" else None),
        execution_enabled=False,limitations=result["limitations"]))
