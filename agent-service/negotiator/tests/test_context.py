"""고정 Snapshot 관계 검증. 합성 데이터만 사용한다."""
import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from negotiator.context_validator import validate_context, review_matches
from negotiator.canonical_hash import canonical_hash
from context_fixtures import make_context, reseal, link, seal, TIME, ASOF, HASH


class ContextTests(unittest.TestCase):
    def test_valid_snapshot(self):
        request, bundle, run = make_context()
        self.assertEqual(validate_context(request, bundle, run).status, "PASS")

    def test_run_project_mismatch_has_no_verified_trace(self):
        request, bundle, run = make_context()
        run["project_id"] = "OTHER"
        result = validate_context(request, bundle, run)
        self.assertEqual(result.status, "BLOCKED")
        self.assertIsNone(result.trace)

    def test_run_id_mismatch(self):
        request, bundle, run = make_context()
        run["run_id"] = "OTHER"
        self.assertIsNone(validate_context(request, bundle, run).trace)

    def test_revision_mismatch(self):
        request, bundle, run = make_context()
        request["trace"]["project_revision"] += 1
        self.assertIn("NEG_REVISION_MISMATCH", validate_context(request, bundle, run).codes)

    def test_bundle_tampering(self):
        request, bundle, run = make_context()
        bundle["captured_at"] = "2026-12-04T02:00:00Z"
        self.assertEqual(validate_context(request, bundle, run).status, "BLOCKED")

    def test_missing_context(self):
        request, bundle, run = make_context()
        bundle["supporting_records"] = [r for r in bundle["supporting_records"] if r["kind"] != "reply_evidence"]
        reseal(request, bundle)
        self.assertIn("NEG_REQUIRED_CONTEXT_MISSING", validate_context(request, bundle, run).codes)

    def test_partial_pagination(self):
        request, bundle, run = make_context()
        bundle["backend_records"][1]["payload"]["data"]["next_cursor"] = "cursor-2"
        reseal(request, bundle)
        self.assertIn("NEG_INCOMPLETE_PAGINATION", validate_context(request, bundle, run).codes)

    def test_unavailable_collection(self):
        request, bundle, run = make_context()
        bundle["snapshot_index"]["collection_status"]["estimates"] = "unavailable"
        reseal(request, bundle)
        self.assertEqual(validate_context(request, bundle, run).status, "REVIEW_REQUIRED")

    def test_email_body_mismatch(self):
        request, bundle, run = make_context()
        request["response"]["body"] = "다른 본문"
        self.assertEqual(validate_context(request, bundle, run).status, "BLOCKED")

    def test_foreign_email(self):
        request, bundle, run = make_context()
        bundle["backend_records"][3]["payload"]["data"]["items"][0]["project_id"] = "OTHER"
        reseal(request, bundle)
        self.assertEqual(validate_context(request, bundle, run).status, "BLOCKED")

    def test_stale_estimate(self):
        request, bundle, run = make_context()
        request["trace"]["baseline_estimate"]["target_version"] = 2
        self.assertEqual(validate_context(request, bundle, run).status, "BLOCKED")

    def test_stale_hash(self):
        request, bundle, run = make_context()
        request["trace"]["baseline_estimate"]["content_hash"] = "b" * 64
        self.assertEqual(validate_context(request, bundle, run).status, "BLOCKED")

    def test_evidence_wrong_email(self):
        request, bundle, run = make_context()
        next(r for r in bundle["supporting_records"] if r["kind"] == "reply_evidence")["data"]["email_id"] = "OTHER"
        reseal(request, bundle)
        self.assertIn("NEG_EVIDENCE_MISMATCH", validate_context(request, bundle, run).codes)

    def test_old_approval_binding(self):
        request, bundle, run = make_context()
        next(r for r in bundle["supporting_records"] if r["kind"] == "approval_proof")["data"]["target"]["target_version"] = 2
        reseal(request, bundle)
        self.assertIn("NEG_APPROVAL_BINDING_MISMATCH", validate_context(request, bundle, run).codes)

    def test_duplicate_record_id(self):
        request, bundle, run = make_context()
        bundle["supporting_records"].append(copy.deepcopy(bundle["supporting_records"][0]))
        reseal(request, bundle)
        self.assertEqual(validate_context(request, bundle, run).status, "BLOCKED")

    def test_as_of_not_mutated(self):
        request, bundle, run = make_context()
        before = copy.deepcopy(request)
        validate_context(request, bundle, run)
        self.assertEqual(request, before)

    def test_unknown_schema_field(self):
        request, bundle, run = make_context()
        request["approved"] = True
        self.assertEqual(validate_context(request, bundle, run).status, "BLOCKED")

    def test_wrong_pointer_fails_closed(self):
        request, bundle, run = make_context()
        request["response"]["reply_evidence_ref"]["pointer"] = "/data/estimate"
        self.assertIn("NEG_POINTER_INVALID", validate_context(request, bundle, run).codes)

    def test_future_response(self):
        request, bundle, run = make_context()
        request["response"]["received_at"] = "2026-12-05T00:00:00Z"
        self.assertIn("NEG_FUTURE_RESPONSE", validate_context(request, bundle, run).codes)

    def test_no_plan_is_not_failed_lookup(self):
        request, bundle, run = make_context()
        bundle["snapshot_index"]["collection_status"]["plans"] = "unavailable"
        reseal(request, bundle)
        # V0.2는 latest_plan=null을 plans complete일 때만 허용한다.
        self.assertEqual(validate_context(request, bundle, run).status, "BLOCKED")

    def test_absence_is_not_official_evidence(self):
        request, bundle, run = make_context()
        bundle["backend_records"][3]["payload"]["data"]["items"] = []
        bundle["supporting_records"] = [r for r in bundle["supporting_records"] if r["kind"] != "reply_evidence"]
        observation={"ref_id":"observation","project_id":"P1","kind":"absence_observation","origin":"synthetic_fixture","source_refs":[],"record_hash":HASH,"data":{"observation_id":"OBS1","send_record_id":"SEND1","estimate":request["trace"]["baseline_estimate"],"window_start":TIME,"window_end":ASOF,"observed_at":ASOF,"mailbox_scope_id":"BOX1","collection_status":"complete","matching_response_count":0,"source_record_refs":[link(bundle["backend_records"][3],"/payload/data")]}}
        bundle["supporting_records"].append(observation)
        for key in ("email_id","source_message_id","body","body_hash","received_at","reply_evidence_ref"):
            request["response"][key] = None
        request["response"]["kind"] = "absence_observation"
        request["response"]["observation_ref"] = link(observation,"/data")
        order=next(r for r in bundle["supporting_records"] if r["kind"]=="response_order")
        for key in ("email_id","source_message_id","body_hash"):
            order["data"]["events"][0][key]=None
        reseal(request,bundle)
        self.assertEqual(validate_context(request,bundle,run).status,"PASS")
        self.assertIsNone(request["response"]["reply_evidence_ref"])
        saved = copy.deepcopy((request, bundle, run))
        observation["data"]["source_record_refs"] = [link(bundle["backend_records"][0], "/payload/data")]
        reseal(request,bundle)
        self.assertEqual(validate_context(request,bundle,run).status,"BLOCKED")
        request,bundle,run = copy.deepcopy(saved)
        next(r for r in bundle["supporting_records"] if r["kind"]=="delivery_proof")["data"]["estimate"] = {**request["trace"]["baseline_estimate"],"target_id":"WRONG"}
        reseal(request,bundle)
        self.assertIn("NEG_EVIDENCE_MISMATCH",validate_context(request,bundle,run).codes)
        request,bundle,run = copy.deepcopy(saved)
        observation=next(r for r in bundle["supporting_records"] if r["kind"]=="absence_observation")
        observation["data"]["collection_status"]="partial"
        reseal(request,bundle)
        self.assertIn("NEG_ABSENCE_UNVERIFIED",validate_context(request,bundle,run).codes)

    def test_estimate_list_and_detail_disagree(self):
        request,bundle,run=make_context()
        bundle["backend_records"][1]["payload"]["data"]["items"][0]["content_hash"]="b"*64
        reseal(request,bundle)
        self.assertIn("NEG_ESTIMATE_MISMATCH",validate_context(request,bundle,run).codes)

    def test_evidence_thread_mismatch(self):
        request,bundle,run=make_context()
        request["response"]["source_message_id"]="SYNTH-REPLY:WRONG:one"
        bundle["backend_records"][3]["payload"]["data"]["items"][0]["source_message_id"]=request["response"]["source_message_id"]
        for r in bundle["supporting_records"]:
            if r["kind"]=="reply_evidence": r["data"]["source_message_id"]=request["response"]["source_message_id"]
            if r["kind"]=="response_order": r["data"]["events"][0]["source_message_id"]=request["response"]["source_message_id"]
        reseal(request,bundle)
        self.assertIn("NEG_EVIDENCE_MISMATCH",validate_context(request,bundle,run).codes)

    def test_future_supporting_and_run_times(self):
        cases=[("delivery_proof","sent_at"),("validation_proof","validated_at"),("approval_proof","decided_at"),("reply_evidence","observed_at")]
        for kind,field in cases:
            with self.subTest(kind=kind):
                request,bundle,run=make_context()
                next(r for r in bundle["supporting_records"] if r["kind"]==kind)["data"][field]="2099-01-01T00:00:00Z"
                reseal(request,bundle)
                self.assertEqual(validate_context(request,bundle,run).status,"BLOCKED")
        request,bundle,run=make_context()
        run["created_at"]="2099-01-01T00:00:00Z"
        self.assertEqual(validate_context(request,bundle,run).status,"BLOCKED")

    def test_fake_approval_decider(self):
        request,bundle,run=make_context()
        next(r for r in bundle["supporting_records"] if r["kind"]=="approval_proof")["data"]["decided_by"]="FAKE-HUMAN"
        reseal(request,bundle)
        self.assertIn("NEG_APPROVAL_BINDING_MISMATCH",validate_context(request,bundle,run).codes)

    def test_condition_and_policy_reference_type(self):
        for field in ("condition_record_refs","policy_record_refs"):
            with self.subTest(field=field):
                request,bundle,run=make_context()
                bundle["snapshot_index"][field]=[link(bundle["backend_records"][0],"/payload/data")]
                reseal(request,bundle)
                self.assertIn("NEG_RECORD_TYPE_MISMATCH",validate_context(request,bundle,run).codes)

    def test_response_order_future_time(self):
        request,bundle,run=make_context()
        next(r for r in bundle["supporting_records"] if r["kind"]=="response_order")["data"]["events"][0]["observed_at"]="2099-01-01T00:00:00Z"
        reseal(request,bundle)
        self.assertEqual(validate_context(request,bundle,run).status,"BLOCKED")

    def test_plan_version_hash_and_currentness(self):
        request,bundle,run=make_context()
        source=Path(__file__).resolve().parents[1]/"references"/"P2_BE_ProductionPlan_EXPECTED_20261203_v0.2.json"
        payload=json.loads(source.read_text(encoding="utf-8"))["detail"]
        payload["data"]["project_id"]="P1"
        for ref in payload["data"]["source_refs"]:
            if ref["kind"]=="project": ref["target_id"]="P1"
        plan={k:payload["data"][k] for k in ("plan_id","plan_version_id","version","content_hash")}
        record=copy.deepcopy(bundle["backend_records"][2])
        record.update(ref_id="plan-detail",operation_id="candidateProductionPlanDetail",response_schema="#/components/schemas/Success_PlanDetail_",payload=payload)
        bundle["backend_records"].append(record)
        bundle["backend_records"][4]["payload"]["data"]["items"]=[copy.deepcopy(plan)]
        bundle["snapshot_index"]["latest_plan_record_ref"]=link(record,"/payload/data")
        request["trace"]["baseline_plan"]=copy.deepcopy(plan)
        reseal(request,bundle)
        self.assertEqual(validate_context(request,bundle,run).status,"PASS")
        for key,value in (("version",2),("content_hash","b"*64)):
            changed=copy.deepcopy(request)
            changed["trace"]["baseline_plan"][key]=value
            self.assertIn("NEG_PLAN_MISMATCH",validate_context(changed,bundle,run).codes)
        payload["data"]["input_current"]=False
        reseal(request,bundle)
        self.assertIn("NEG_STALE_PLAN",validate_context(request,bundle,run).codes)

    def test_review_binding_invalidates_all_changed_fields(self):
        request,bundle,run=make_context()
        binding={"schema_version":"negotiator.review-binding.v0.2","project_id":"P1","project_revision":1,"latest_estimate":request["trace"]["baseline_estimate"],"latest_plan":None,"response_event_id":"EVENT1","response_body_hash":request["response"]["body_hash"],"absence_observation_ref":None,"context_bundle":request["context_bundle"],"evidence_refs":[request["response"]["reply_evidence_ref"]],"delivery_refs":[],"approval_refs":[],"validation_refs":[],"condition_refs":[],"unresolved_condition_ids":[],"policy_refs":[],"reference_manifest":request["reference_manifest"],"ruleset_version":request["ruleset_version"],"prompt_version":request["prompt_version"],"review_subject_hash":HASH}
        review={"review_id":"SYNTH-REVIEW","review_version":1,"target_trace":request["trace"],"binding":copy.deepcopy(binding),"binding_hash":canonical_hash("review_binding",binding),"decision":"accepted","reviewer_id":"SYNTH-HUMAN","reviewed_at":ASOF,"reason":"합성 검증","origin":"human_review_fixture","authority":"analysis_review_only","execution_authorized":False}
        self.assertTrue(review_matches(review,binding))
        for field,value in (("context_bundle",{"bundle_id":"BUNDLE2","bundle_hash":HASH}),("evidence_refs",[]),("policy_refs",[link(bundle["supporting_records"][0],"/data")]),("unresolved_condition_ids",["NEW"]),("ruleset_version","new.rules"),("review_subject_hash","b"*64)):
            with self.subTest(field=field):
                changed=copy.deepcopy(binding)
                changed[field]=value
                self.assertFalse(review_matches(review,changed))


if __name__ == "__main__":
    unittest.main()
