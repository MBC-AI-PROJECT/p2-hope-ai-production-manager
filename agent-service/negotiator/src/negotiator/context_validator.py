"""Schema 이후 고정 Snapshot의 관계만 검증한다. 외부 호출/승인/분류 없음."""
from dataclasses import dataclass
from datetime import datetime
from copy import deepcopy
import re

from .canonical_hash import canonical_hash, body_hash
from .schema_validation import validate, SchemaError


@dataclass(frozen=True)
class ContextResult:
    status: str
    codes: tuple[str, ...]
    trace: dict | None


def _time(value):
    return datetime.fromisoformat(value.upper().replace("Z", "+00:00"))


def _record_hash(record):
    return canonical_hash("record", {k: v for k, v in record.items() if k != "record_hash"})


def _links(value):
    if isinstance(value, dict):
        if set(value) == {"ref_id", "record_hash", "pointer"}:
            yield value
        else:
            for child in value.values():
                yield from _links(child)
    elif isinstance(value, list):
        for child in value:
            yield from _links(child)


def _pointer(value, pointer):
    if not pointer:
        return value
    for token in pointer[1:].split("/"):
        token = token.replace("~1", "/").replace("~0", "~")
        if isinstance(value, list):
            if not re.fullmatch(r"0|[1-9][0-9]*", token):
                raise KeyError(token)
            value = value[int(token)]
        else:
            value = value[token]
    return value


def validate_context(request, bundle, run_context, *, openapi_path=None):
    """로컬 Launcher의 별도 RunContext와 비교. Reference 승인은 별도 gate 책임."""
    errors, reviews = [], []
    trace = None

    def fail(code, review=False):
        target = reviews if review else errors
        if code not in target:
            target.append(code)

    def finish():
        return ContextResult("BLOCKED" if errors else "REVIEW_REQUIRED" if reviews else "PASS",
                             tuple(errors + reviews), deepcopy(trace))

    try:
        validate("input", request, openapi_path=openapi_path)
        validate("context", bundle, openapi_path=openapi_path)
        validate("run-context", run_context)
    except (SchemaError, ValueError, TypeError, RecursionError):
        fail("NEG_SCHEMA_INVALID")
        return finish()
    expected = request["trace"]
    if any(expected[k] != run_context[k] for k in ("project_id", "run_id", "request_id", "analysis_id")):
        fail("NEG_EXECUTION_TRACE_MISMATCH")
        return finish()
    if request["run_context_id"] != run_context["run_id"]:
        # V0.2 RunContext에는 별도 ID가 없어 run_id로만 조회한다.
        fail("NEG_EXECUTION_TRACE_MISMATCH")
        return finish()
    trace = expected
    project = trace["project_id"]
    if project != bundle["project_id"]:
        fail("NEG_PROJECT_MISMATCH")
    if request["context_bundle"] != {"bundle_id": bundle["bundle_id"], "bundle_hash": canonical_hash("context", bundle)}:
        fail("NEG_CONTEXT_HASH_MISMATCH")
    if request["reference_manifest"] != bundle["manifest_ref"]:
        fail("NEG_MANIFEST_MISMATCH")
    as_of = _time(request["as_of"])
    if _time(run_context["created_at"]) > as_of:
        fail("NEG_FUTURE_CONTEXT")
    if _time(bundle["captured_at"]) > as_of:
        fail("NEG_FUTURE_CONTEXT")
    records = bundle["backend_records"] + bundle["supporting_records"]
    index = {}
    for record in records:
        if record["ref_id"] in index:
            fail("NEG_DUPLICATE_RECORD_ID")
        index[record["ref_id"]] = record
        if record["project_id"] != project:
            fail("NEG_PROJECT_MISMATCH")
        if "payload" in record:
            if record["payload_canonical_hash"] != canonical_hash("record", record["payload"]):
                fail("NEG_RECORD_HASH_MISMATCH")
            if _time(record["captured_at"]) > as_of:
                fail("NEG_FUTURE_CONTEXT")
            def owners(value):
                if isinstance(value, dict):
                    if "project_id" in value and value["project_id"] != project:
                        fail("NEG_PROJECT_MISMATCH")
                    for child in value.values():
                        owners(child)
                elif isinstance(value, list):
                    for child in value:
                        owners(child)
            owners(record["payload"])
        elif record["record_hash"] != _record_hash(record):
            fail("NEG_RECORD_HASH_MISMATCH")
        if "data" in record and record["kind"] != "policy":
            for key in ("observed_at","sent_at","validated_at","decided_at","opened_at","resolved_at"):
                value = record["data"].get(key)
                if value is not None and _time(value) > as_of:
                    fail("NEG_FUTURE_CONTEXT")

    def resolve(link, *, operation=None, kind=None):
        if link is None or link["ref_id"] not in index:
            fail("NEG_REQUIRED_CONTEXT_MISSING", True)
            return None
        record = index[link["ref_id"]]
        if kind and record.get("kind") != kind:
            fail("NEG_RECORD_TYPE_MISMATCH")
            return None
        if kind and link["pointer"] != "/data":
            fail("NEG_POINTER_INVALID")
            return None
        if operation and link["pointer"] != "/payload/data":
            if operation != "B21" or not re.fullmatch(r"/payload/data/items/(0|[1-9][0-9]*)", link["pointer"]):
                fail("NEG_POINTER_INVALID")
                return None
        if link["record_hash"] != _record_hash(record):
            fail("NEG_RECORD_HASH_MISMATCH")
        if operation and record.get("operation_id") != operation or kind and record.get("kind") != kind:
            fail("NEG_RECORD_TYPE_MISMATCH")
            return None
        try:
            return _pointer(record, link["pointer"])
        except (KeyError, IndexError, TypeError, ValueError):
            fail("NEG_POINTER_INVALID")
            return None

    for link in _links([bundle["snapshot_index"], bundle["supporting_records"], request["response"]]):
        resolve(link)
    graph = {r["ref_id"]: [x["ref_id"] for x in _links(r) if x["ref_id"] in index] for r in records}
    visiting, done = set(), set()
    def visit(node):
        if node in visiting:
            fail("NEG_REFERENCE_CYCLE")
            return
        if node in done:
            return
        visiting.add(node)
        for nxt in graph[node]:
            visit(nxt)
        visiting.remove(node)
        done.add(node)
    for node in graph:
        visit(node)

    snapshot = bundle["snapshot_index"]
    for field, kind in (("condition_record_refs","condition_record"),("policy_record_refs","policy")):
        for ref in snapshot[field]:
            resolve(ref,kind=kind)
    for status in snapshot["collection_status"].values():
        if status != "complete":
            fail("NEG_INCOMPLETE_CONTEXT", True)

    def pages(links, operation, identity):
        result, ids = [], set()
        if len(links) > 1:
            # 응답 cursor만으로 누락 없는 요청 cursor 연쇄를 입증할 수 없다.
            fail("NEG_PAGINATION_CHAIN_UNVERIFIABLE", True)
        for pos, link in enumerate(links):
            page = resolve(link, operation=operation)
            if not isinstance(page, dict) or "items" not in page or "next_cursor" not in page:
                fail("NEG_REQUIRED_CONTEXT_MISSING", True)
                continue
            if pos == len(links) - 1 and page["next_cursor"] is not None:
                fail("NEG_INCOMPLETE_PAGINATION", True)
            for item in page["items"]:
                if item[identity] in ids:
                    fail("NEG_DUPLICATE_PAGE_ITEM")
                ids.add(item[identity])
                result.append(item)
        return result

    project_data = resolve(snapshot["project_record_ref"], operation="B04")
    if not isinstance(project_data, dict) or project_data.get("project_id") != project:
        fail("NEG_PROJECT_MISMATCH")
    elif project_data.get("revision") != trace["project_revision"]:
        fail("NEG_REVISION_MISMATCH")
    estimates = pages(snapshot["estimate_list_record_refs"], "B16", "document_version_id")
    plans = pages(snapshot["plan_list_record_refs"], "candidateProductionPlanList", "plan_version_id")
    emails = pages(snapshot["email_record_refs"], "B06", "email_id")
    approvals = pages(snapshot["approval_record_refs"], "B21", "approval_id")
    latest = resolve(snapshot["latest_estimate_record_ref"], operation="B17")
    eref = trace["baseline_estimate"]
    def agrees(value, ref):
        return isinstance(value, dict) and all(value.get(k) == v for k, v in ref.items())
    if not estimates or len({x["target_id"] for x in estimates}) != 1:
        fail("NEG_LATEST_ESTIMATE_UNVERIFIED", True)
    elif not agrees(latest, eref) or not agrees(max(estimates, key=lambda x: x["target_version"]), eref):
        fail("NEG_ESTIMATE_MISMATCH")
    if len({x["target_version"] for x in estimates}) != len(estimates):
        fail("NEG_LATEST_ESTIMATE_UNVERIFIED", True)
    pref = trace["baseline_plan"]
    if pref is None:
        if plans or snapshot["latest_plan_record_ref"] is not None:
            fail("NEG_PLAN_MISMATCH")
    else:
        plan = resolve(snapshot["latest_plan_record_ref"], operation="candidateProductionPlanDetail")
        if not plans or len({x["plan_id"] for x in plans}) != 1:
            fail("NEG_LATEST_PLAN_UNVERIFIED", True)
        elif not agrees(plan, pref) or not agrees(max(plans, key=lambda x: x["version"]), pref):
            fail("NEG_PLAN_MISMATCH")
        if isinstance(plan, dict) and (not plan.get("input_current") or plan.get("input_project_revision") != trace["project_revision"]):
            fail("NEG_STALE_PLAN", True)

    response = request["response"]
    if response["referenced_estimate"] is None:
        fail("NEG_ESTIMATE_TARGET_UNKNOWN", True)
    elif response["referenced_estimate"] != eref:
        fail("NEG_STALE_RESPONSE", True)
    if response["kind"] == "message":
        matches = [e for e in emails if e["email_id"] == response["email_id"]]
        if len(matches) != 1:
            fail("NEG_EMAIL_MISMATCH")
        elif any(matches[0].get(k) != response[k] for k in ("body", "source_message_id", "received_at")):
            fail("NEG_EMAIL_MISMATCH")
        if response["body_hash"] != body_hash(response["body"]):
            fail("NEG_BODY_HASH_MISMATCH")
        if _time(response["received_at"]) > as_of:
            fail("NEG_FUTURE_RESPONSE")
        evidence = resolve(response["reply_evidence_ref"], kind="reply_evidence")
        if isinstance(evidence, dict):
            if not response["source_message_id"].startswith("SYNTH-REPLY:" + evidence["send_record_id"] + ":"):
                fail("NEG_EVIDENCE_MISMATCH")
            if any(evidence.get(k) != response[k] for k in ("email_id", "source_message_id", "body_hash")) or evidence.get("response_event_id") != trace["response_event_id"] or evidence.get("estimate") != response["referenced_estimate"]:
                fail("NEG_EVIDENCE_MISMATCH")
            deliveries = [r["data"] for r in records if r.get("kind") == "delivery_proof" and r["data"]["send_record_id"] == evidence["send_record_id"]]
            if len(deliveries) != 1:
                fail("NEG_REQUIRED_CONTEXT_MISSING", True)
            elif deliveries[0]["estimate"] != evidence["estimate"]:
                fail("NEG_EVIDENCE_MISMATCH")
    else:
        observation = resolve(response["observation_ref"], kind="absence_observation")
        if isinstance(observation, dict):
            if observation["collection_status"] != "complete" or observation["matching_response_count"] != 0:
                fail("NEG_ABSENCE_UNVERIFIED", True)
            if not (_time(observation["window_start"]) <= _time(observation["window_end"]) <= _time(observation["observed_at"]) <= as_of):
                fail("NEG_OBSERVATION_WINDOW_INVALID")
            if observation["estimate"] != eref:
                fail("NEG_ESTIMATE_MISMATCH")
            deliveries = [r["data"] for r in records if r.get("kind") == "delivery_proof" and r["data"]["send_record_id"] == observation["send_record_id"]]
            if len(deliveries) != 1:
                fail("NEG_REQUIRED_CONTEXT_MISSING", True)
            elif deliveries[0]["estimate"] != eref or _time(deliveries[0]["sent_at"]) > _time(observation["window_start"]):
                fail("NEG_EVIDENCE_MISMATCH")
            for ref in observation["source_record_refs"]:
                resolve(ref, operation="B06")
            if {ref["ref_id"] for ref in observation["source_record_refs"]} != {ref["ref_id"] for ref in snapshot["email_record_refs"]}:
                fail("NEG_ABSENCE_UNVERIFIED", True)
            if any(_time(observation["window_start"]) <= _time(e["received_at"]) <= _time(observation["window_end"]) for e in emails):
                fail("NEG_ABSENCE_UNVERIFIED", True)
    order = resolve(snapshot["response_order_ref"], kind="response_order")
    if isinstance(order, dict):
        if len({e["response_event_id"] for e in order["events"]}) != len(order["events"]):
            fail("NEG_RESPONSE_EVENT_MISMATCH")
        if any(_time(e["observed_at"]) > as_of for e in order["events"]):
            fail("NEG_FUTURE_CONTEXT")
        if order["completeness"] != "complete" or order["as_of"] != request["as_of"]:
            fail("NEG_RESPONSE_ORDER_UNVERIFIED", True)
        matches = [e for e in order["events"] if e["response_event_id"] == trace["response_event_id"]]
        if len(matches) != 1:
            fail("NEG_RESPONSE_EVENT_MISMATCH")
        elif any(matches[0][k] != response[k] for k in ("email_id", "source_message_id", "body_hash", "referenced_estimate")):
            fail("NEG_RESPONSE_EVENT_MISMATCH")
        if any(e["supersedes_event_id"] == trace["response_event_id"] for e in order["events"]):
            fail("NEG_STALE_RESPONSE", True)
    for record in bundle["supporting_records"]:
        data = record["data"]
        if record["kind"] == "approval_proof":
            validation = resolve(data["validation_ref"], kind="validation_proof")
            actual = resolve(data["source_approval_ref"], operation="B21")
            if not isinstance(validation, dict) or not isinstance(actual, dict):
                continue
            if validation["target"] != data["target"] or not agrees(actual, data["target"]) or actual.get("approval_id") != data["approval_id"] or actual.get("validation_id") != validation["validation_id"] or actual.get("approval_status") != data["status"]:
                fail("NEG_APPROVAL_BINDING_MISMATCH")
            if actual.get("decided_by") != data["decided_by"] or actual.get("decided_at") != data["decided_at"]:
                fail("NEG_APPROVAL_BINDING_MISMATCH")
            if data["target"]["target_type"] == "ESTIMATE" and not agrees(data["target"], eref):
                fail("NEG_APPROVAL_BINDING_MISMATCH")
            if data["status"] == "approved" and validation["result"] != "passed":
                fail("NEG_APPROVAL_BINDING_MISMATCH")
        if record["kind"] == "delivery_proof":
            approval = resolve(data["email_approval_ref"], kind="approval_proof")
            validation = resolve(data["email_validation_ref"], kind="validation_proof")
            if isinstance(approval, dict) and (approval["target"] != data["email_document"] or approval["status"] != "approved"):
                fail("NEG_APPROVAL_BINDING_MISMATCH")
            if isinstance(validation, dict) and (validation["target"] != data["email_document"] or validation["result"] != "passed"):
                fail("NEG_APPROVAL_BINDING_MISMATCH")
            if not data["recipient_address"].lower().endswith(".invalid"):
                fail("NEG_NON_SYNTHETIC_RECIPIENT")
            if project_data and data["recipient_client_id"] != project_data["client_id"]:
                fail("NEG_DELIVERY_MISMATCH")
    return finish()


def review_matches(review, binding):
    """동일한 전체 Binding일 때만 분석 Review 재사용 가능. 실행 권한 없음."""
    try:
        validate("review", review)
        validate("review-binding", binding)
    except SchemaError:
        return False
    trace = review["target_trace"]
    aligned = (trace["project_id"] == binding["project_id"]
               and trace["project_revision"] == binding["project_revision"]
               and trace["response_event_id"] == binding["response_event_id"]
               and trace["baseline_estimate"] == binding["latest_estimate"]
               and trace["baseline_plan"] == binding["latest_plan"])
    return (aligned and review["decision"] == "accepted" and review["binding"] == binding
            and review["binding_hash"] == canonical_hash("review_binding", binding))
