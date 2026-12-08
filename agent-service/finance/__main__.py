"""승인된 고정 합성 session 개발 실행. 최종 Demo 인증 명령이 아니다."""
import argparse
import json
from .synthetic import load_fixture, principal, request
from .schema_guard import canonical_hash
from .mock_adapter import MockAdapter
from .workflow_engine import FinanceRuntime


def main():
    parser=argparse.ArgumentParser(description='Finance 합성 오프라인 개발 실행')
    parser.add_argument('--scenario',choices=('draft','revision','settled','allocation'),default='draft')
    args=parser.parse_args()
    data,digest=load_fixture(args.scenario)
    workflow={'draft':'draft_invoice','revision':'revise_invoice','settled':'settlement_review','allocation':'allocation_review'}[args.scenario]
    actor=principal()
    adapter=MockAdapter(data,digest,actor,fresh_synthetic_session=True)
    output=FinanceRuntime(adapter,actor).run(request(data,workflow))
    print(json.dumps(output,ensure_ascii=True,indent=2))
    return 0 if output.get('diagnostic_status')=='PASS' else 2


if __name__=='__main__':
    raise SystemExit(main())
