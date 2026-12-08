"""Assemble recorded read-only inputs; never mint receipts, run agents or call APIs."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'docs/multi-agent-integration/evidence'
PINS = {
    'v30-verification/actual-verification-input.json': '6c6a8bed783d08baeee6489afba8b085767f736af66c3824493dAD111a2957b2'.lower(),
    'v31-handoff/approved-handoff.json': '6d6c2eaf720d6c9337a7de23d9622f8c815ed35c71b2eceacb150ab9c27395ee',
}


def assemble(evidence=EVIDENCE):
    loaded = {}
    for name, expected in PINS.items():
        raw = (evidence / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError('RECORDED_INPUT_HASH_MISMATCH: ' + name)
        loaded[name] = json.loads(raw.decode('utf-8-sig'))
    approved = loaded['v31-handoff/approved-handoff.json']
    verification = loaded['v30-verification/actual-verification-input.json']
    if approved['estimate'] != verification['estimate']:
        raise ValueError('RECORDED_ESTIMATE_MISMATCH')
    expected = dict(verification['expected_target'],
                    approval_id=approved['approval']['approval_id'],
                    project_revision=approved['project']['revision'])
    historical = {
        stage: dict(scope='PRIOR_ACTUAL_RECEIPT_REUSED', new_execution=False, reference=ref)
        for stage, ref in (
            ('communication', 'B08 prior saved draft; no send'),
            ('producer', 'v29-business/plan-save-result.json'),
            ('estimator', 'v29-business/estimate-execution-result.json'))
    }
    # These are historical references, not newly verified files or receipts.
    return deepcopy(dict(approved=approved, verification_bundle=verification,
        expected_target=expected, historical_receipts=historical,
        offline_records={'scope': 'PRIOR_SYNTHETIC_RUNS_NOT_REEXECUTED',
            'negotiator': 'v31-handoff/negotiator-result.json',
            'finance': 'v31-handoff/finance-focused-results.json'}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / '.release-local/final-readonly-input.json')
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to((ROOT / '.release-local').resolve()):
        parser.error('Output must stay inside this clone .release-local directory')
    value = assemble()
    output.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation protects prior snapshots from silent replacement.
    with output.open('x', encoding='utf-8', newline='\n') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
    print(json.dumps({'scope': 'RECORDED_INPUT_ASSEMBLY_ONLY', 'keys': sorted(value),
        'output_sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
        'business_calls': 0, 'new_receipts': 0}))


if __name__ == '__main__':
    main()
