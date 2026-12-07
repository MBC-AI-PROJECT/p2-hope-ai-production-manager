"""Context Foundation 전용 합성 자료. 공식 EXPECTED 실행 결과가 아니다."""
from copy import deepcopy
from negotiator.canonical_hash import canonical_hash, body_hash

TIME = "2026-12-04T00:00:00Z"
ASOF = "2026-12-04T01:00:00Z"
HASH = "a" * 64


def seal(record):
    if "payload" in record:
        record["payload_canonical_hash"] = canonical_hash("record", record["payload"])
    else:
        record["record_hash"] = canonical_hash("record", {k:v for k,v in record.items() if k != "record_hash"})


def link(record, pointer):
    return {"ref_id": record["ref_id"], "record_hash": canonical_hash("record", {k:v for k,v in record.items() if k != "record_hash"}), "pointer": pointer}


def reseal(request, bundle):
    records = bundle["backend_records"] + bundle["supporting_records"]
    index = {r["ref_id"]: r for r in records}
    def update(value):
        if isinstance(value, dict):
            if set(value) == {"ref_id", "record_hash", "pointer"}:
                target = index.get(value["ref_id"])
                if target:
                    value["record_hash"] = link(target, value["pointer"])["record_hash"]
            else:
                for child in value.values(): update(child)
        elif isinstance(value, list):
            for child in value: update(child)
    # Fixture 그래프는 validation → approval → delivery → evidence 순 DAG이다.
    for record in bundle["backend_records"]: seal(record)
    for record in bundle["supporting_records"]:
        update(record)
        seal(record)
    update(bundle["snapshot_index"])
    update(request["response"])
    request["context_bundle"]["bundle_hash"] = canonical_hash("context", bundle)


def make_context():
    estimate = {"document_version_id":"DOC-E1","target_id":"E1","target_version":1,"content_hash":HASH}
    email_doc = {"target_type":"EMAIL","document_version_id":"DOC-M1","target_id":"M1","target_version":1,"content_hash":HASH}
    def backend(ref, op, schema, data):
        record={"ref_id":ref,"project_id":"P1","origin":"synthetic_fixture","operation_id":op,"response_schema":"#/components/schemas/"+schema,"captured_at":TIME,"payload":{"data":data,"meta":{"request_id":"fixture","schema_version":"1.1"}},"payload_canonical_hash":HASH}
        seal(record)
        return record
    def support(ref, kind, data):
        record={"ref_id":ref,"project_id":"P1","kind":kind,"origin":"synthetic_fixture","source_refs":[],"record_hash":HASH,"data":data}
        seal(record)
        return record
    project={"project_id":"P1","client_id":"C1","project_family_id":"F1","title":"합성 프로젝트","status":"awaiting_client","revision":1,"requirements":{"video_type":None,"budget_krw":None,"shoot_date":None,"location_label":None,"delivery_date":None,"deliverable_spec":None,"missing_fields":[]},"synthetic":True,"contract_id":None,"contract":None}
    est={**estimate,"project_id":"P1","target_type":"ESTIMATE","status":"approved","materialization_status":"ready","created_at":TIME,"currency":"KRW","subtotal_krw":0,"fee_krw":0,"taxable_krw":0,"tax_krw":0,"total_krw":0}
    detail={**est,"items":[],"fee_bps":0,"tax_bps":0,"pricing_date":"2026-12-04","scope":{},"evidence_refs":[]}
    email={"email_id":"MAIL1","project_id":"P1","source_message_id":"SYNTH-REPLY:SEND1:one","sender":"client@example.invalid","received_at":TIME,"subject":"합성 문의","body":"납품 일정이 궁금합니다.","synthetic":True}
    approval={**email_doc,"approval_id":"APR1","project_id":"P1","validation_id":"VAL1","approval_status":"approved","requested_by":"HUMAN1","approved_by":"HUMAN1","approved_at":TIME,"decided_by":"HUMAN1","decided_at":TIME,"comment":"합성","created_at":TIME}
    back=[backend("project","B04","Success_ProjectDetail_",project),backend("est-list","B16","Success_Page_Estimate__",{"items":[est],"next_cursor":None}),backend("est-detail","B17","Success_EstimateDetail_",detail),backend("emails","B06","Success_Page_Email__",{"items":[email],"next_cursor":None}),backend("plans","candidateProductionPlanList","Success_Page_PlanReceipt__",{"items":[],"next_cursor":None}),backend("approvals","B21","Success_Page_Approval__",{"items":[approval],"next_cursor":None})]
    validation=support("validation","validation_proof",{"validation_id":"VAL1","target":email_doc,"result":"passed","validated_at":TIME,"issue_codes":[]})
    apr=support("approval","approval_proof",{"approval_id":"APR1","target":email_doc,"validation_ref":link(validation,"/data"),"status":"approved","decided_by":"HUMAN1","decided_at":TIME,"source_approval_ref":link(back[5],"/payload/data/items/0")})
    delivery=support("delivery","delivery_proof",{"send_record_id":"SEND1","estimate":estimate,"email_document":email_doc,"email_approval_ref":link(apr,"/data"),"email_validation_ref":link(validation,"/data"),"recipient_client_id":"C1","recipient_address":"client@example.invalid","sent_at":TIME,"mode":"demo","status":"simulated_sent"})
    evidence=support("reply","reply_evidence",{"evidence_id":"EVID1","response_event_id":"EVENT1","email_id":"MAIL1","source_message_id":"SYNTH-REPLY:SEND1:one","body_hash":body_hash(email["body"]),"send_record_id":"SEND1","estimate":estimate,"observed_at":TIME})
    order=support("order","response_order",{"as_of":ASOF,"completeness":"complete","events":[{"response_event_id":"EVENT1","email_id":"MAIL1","source_message_id":"SYNTH-REPLY:SEND1:one","body_hash":body_hash(email["body"]),"observed_at":TIME,"referenced_estimate":estimate,"supersedes_event_id":None}]})
    manifest={"manifest_id":"SYNTH-MANIFEST","manifest_hash":HASH,"trust_anchor_id":"SYNTH-ANCHOR"}
    bundle={"schema_version":"negotiator.context.v0.2","bundle_id":"BUNDLE1","project_id":"P1","synthetic":True,"captured_at":TIME,"backend_contract_version":"0.12-candidate","manifest_ref":manifest,"snapshot_index":{"project_record_ref":link(back[0],"/payload/data"),"estimate_list_record_refs":[link(back[1],"/payload/data")],"latest_estimate_record_ref":link(back[2],"/payload/data"),"plan_list_record_refs":[link(back[4],"/payload/data")],"latest_plan_record_ref":None,"email_record_refs":[link(back[3],"/payload/data")],"approval_record_refs":[link(back[5],"/payload/data")],"condition_record_refs":[],"policy_record_refs":[],"collection_status":dict.fromkeys(["estimates","plans","emails","approvals","conditions","response_events"],"complete"),"response_order_ref":link(order,"/data")},"backend_records":back,"supporting_records":[validation,apr,delivery,evidence,order]}
    trace={"project_id":"P1","run_id":"RUN1","request_id":"REQ1","analysis_id":"AN1","response_event_id":"EVENT1","project_revision":1,"baseline_estimate":deepcopy(estimate),"baseline_plan":None}
    request={"schema_version":"negotiator.input.v0.2","trace":trace,"mode":"offline_mock","synthetic":True,"idempotency_key":"KEY1","run_context_id":"RUN1","response":{"kind":"message","email_id":"MAIL1","source_message_id":"SYNTH-REPLY:SEND1:one","body":email["body"],"body_hash":body_hash(email["body"]),"received_at":TIME,"observation_ref":None,"reply_evidence_ref":link(evidence,"/data"),"referenced_estimate":deepcopy(estimate)},"requested_changes":[],"context_bundle":{"bundle_id":"BUNDLE1","bundle_hash":HASH},"reference_manifest":deepcopy(manifest),"ruleset_version":"negotiator.rules.v0.2","prompt_version":"negotiator.system.v0.2","as_of":ASOF}
    run={"run_id":"RUN1","request_id":"REQ1","analysis_id":"AN1","project_id":"P1","mode":"offline_mock","synthetic":True,"created_at":TIME}
    reseal(request,bundle)
    return request,bundle,run
