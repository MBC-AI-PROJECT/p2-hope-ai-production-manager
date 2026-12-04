"""Offline test runner with denied external-effect audit events and source digests."""
import contextlib
import hashlib
import io
import json
import sys
import unittest
from datetime import datetime,timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(ROOT/"agent-service"))
denied=[]
def guard(event,args):
    if event.startswith(("socket.","subprocess.","sqlite3.")) or event in ("os.system","os.startfile"):
        denied.append(event)
        raise RuntimeError("External effect forbidden: "+event)

def main():
    out=ROOT/"docs/verification/evidence"
    out.mkdir(parents=True,exist_ok=True)
    source_paths=sorted(list((ROOT/"agent-service/verification").rglob("*"))+
        list(HERE.glob("*.py"))+[ROOT/"agent-service/run_verification_offline.py"])
    digest=lambda:{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in source_paths if p.is_file() and "__pycache__" not in p.parts}
    before=digest()
    sys.addaudithook(guard)
    from audit_support import AuditResult,install
    from verification.runtime import Runtime
    original_finish=install(Runtime)
    stream=io.StringIO()
    suite=unittest.defaultTestLoader.discover(str(HERE),pattern="test_*.py")
    result=unittest.TextTestRunner(stream=stream,verbosity=2,resultclass=AuditResult).run(suite)
    from run_verification_offline import main as cli_main
    stdout=io.StringIO()
    with contextlib.redirect_stdout(stdout):
        cli_exit=cli_main(["--demo","all"])
    demos=json.loads(stdout.getvalue())
    expected={"A":"PASS","B":"FAIL","C":"FAIL","F":"REVIEW_REQUIRED","D":"REVIEW_REQUIRED","E":"FAIL"}
    demo_checks={d["demo"]:(d.get("result",{}).get("diagnostic_status")==expected[d["demo"]]
                  if d["demo"] in expected else d["implementation_status"]=="NOT_IMPLEMENTED") for d in demos}
    from verification.multi_target import handoff
    outcomes=[c["result"] for d in demos for c in (d["cases"] if "cases" in d else [d])]
    counters=("mock_calls","actual_external_calls","approval_requests","approval_decisions","business_executions")
    demo_totals={k:sum(r["call_ledger"][k] for r in outcomes) for k in counters}
    handoffs=[handoff(r) for r in outcomes]
    from verification.runtime import Runtime
    from verification.multi_target import load_cases
    bank=load_cases()["fixtures/multi_target_v02.json"]["cases"]
    target_samples=[]
    for name in ("email","estimate","production_plan","customer_explicit_acceptance","contract","payment","delivery","invoice"):
        for kind,scenario in (("normal","v2_"+name),("review","v2_review_"+name),("error","v2_"+name)):
            data=json.loads(json.dumps(bank[scenario]["input"]))
            if kind=="error":data["project_id"]="OTHER-PROJECT"
            response=Runtime().verify(data,scenario=scenario)
            target_samples.append(dict(kind=kind,handoff=handoff(response),call_ledger=response["call_ledger"]))
    sample_ok=all(x["handoff"]["diagnostic_status"]=={"normal":"PASS","review":"REVIEW_REQUIRED","error":"FAIL"}[x["kind"]] for x in target_samples)
    immutable=before==digest()
    ok=result.wasSuccessful() and not denied and immutable and all(demo_checks.values()) and cli_exit==0 and sample_ok
    stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    measured={key:sum(o["ledger_delta"].get(key,0) for o in AuditResult.observations)
              for key in counters}
    report=dict(timestamp_utc=stamp,mode="MOCK/SYNTHETIC",python=sys.version,
        qa_status="PASS" if ok else "FAIL",tests=result.testsRun,failures=len(result.failures),
        errors=len(result.errors),skipped=len(result.skipped),denied_external_attempts=denied,
        observed_external_calls=0,approval_decisions=0,business_executions=0,
        source_immutable=immutable,source_sha256=before,demo_checks=demo_checks,
        method_outcomes=AuditResult.methods,subtest_variants=AuditResult.variants,
        subtest_count=len(AuditResult.variants),measured_all_runtime_calls=measured,
        demos=demos,demo_call_totals=demo_totals,handoffs=handoffs,target_sample_checks=sample_ok,target_handoffs=target_samples,limitations=["Python audit hooks cover socket/subprocess/sqlite/system events; not an OS sandbox.",
                                "Test scenarios remain synthetic, not Backend validation evidence."])
    (out/(stamp+"-tests.txt")).write_text(stream.getvalue(),encoding="utf-8")
    (out/(stamp+"-report.json")).write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps({k:report[k] for k in ("qa_status","tests","failures","errors","skipped","denied_external_attempts","source_immutable","demo_checks")}))
    (out/(stamp+"-handoffs.json")).write_text(json.dumps(handoffs,indent=2),encoding="utf-8")
    (out/(stamp+"-target-handoffs.json")).write_text(json.dumps(target_samples,indent=2),encoding="utf-8")
    (out/(stamp+"-observations.json")).write_text(json.dumps(AuditResult.observations,indent=2),encoding="utf-8")
    Runtime._finish=original_finish
    print("Measured demo ledger: "+json.dumps(demo_totals))
    print("Evidence: "+str((out/(stamp+"-report.json")).relative_to(ROOT)))
    return 0 if ok else 1

if __name__=="__main__":raise SystemExit(main())
