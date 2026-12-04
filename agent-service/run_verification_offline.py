"""CLI for fixed synthetic demonstrations; stdout only, no server or network."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from verification.runtime import Runtime
from verification.references import load
from verification.contracts import check

DEMOS={"A":"estimate","B":"estimate_failed","C":"old_approval","D":"v2_customer_conditional_acceptance","E":"v2_duplicate_deduction","F":"timeout"}

def demo(name):
    scenario=DEMOS[name]
    if scenario is None:
        return dict(demo=name,implementation_status="NOT_IMPLEMENTED",actual_result="NOT_TESTED",
                    mode="MOCK/SYNTHETIC",actual_external_calls=0,execution_enabled=False)
    if scenario.startswith("v2_"):
        result=Runtime().verify_case(scenario)
        check(result,load()[0]["schemas/output.json"])
        item=dict(demo=name,implementation_status="IMPLEMENTED",mode="MOCK/SYNTHETIC",result=result)
        if name=="E":
            second=Runtime().verify_case("v2_draft_snapshot")
            item["cases"]=[dict(case="duplicate_advance",result=result),
                           dict(case="draft_snapshot_changed",result=second)]
        return item
    assets,_=load()
    result=Runtime().verify(assets["fixtures/cases.json"]["cases"][scenario]["input"],scenario=scenario)
    check(result,assets["schemas/output.json"])
    return dict(demo=name,implementation_status="IMPLEMENTED",result=result)

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo",choices=list(DEMOS)+["all"])
    group.add_argument("--input",type=Path)
    parser.add_argument("--scenario",default="email",help="Host-selected pinned fixture; never read from document text.")
    parser.add_argument("--key",default="cli-1")
    args=parser.parse_args(argv)
    if args.demo:
        output=[demo(name) for name in DEMOS] if args.demo=="all" else demo(args.demo)
        code=0
    else:
        try:
            if args.input.stat().st_size>262144: raise ValueError("input_too_large")
            raw=args.input.read_text(encoding="utf-8")
        except (OSError,ValueError,UnicodeError):
            print(json.dumps({"error":"VER_INPUT_FILE_INVALID","mode":"MOCK/SYNTHETIC"}))
            return 2
        output=Runtime().verify(raw,scenario=args.scenario,key=args.key)
        code=0 if output["diagnostic_status"]=="PASS" else 2
    print(json.dumps(output,ensure_ascii=True,indent=2))
    return code

if __name__=="__main__": raise SystemExit(main())
