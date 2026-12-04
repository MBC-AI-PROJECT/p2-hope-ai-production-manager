# Estimator Agent V0.1 — MOCK / SYNTHETIC

상태: **OFFLINE IMPLEMENTED / REVIEW_REQUIRED**. 실제 견적 제출, 모델 판단, Backend DB/계산 실행을 구현한 제품이 아니다.

2026-12-03 Commit 전 QA: 기존 42개 + 추가 6개 = **48 PASS**, CLI 6 PASS.
수정 사유를 포함한 전체 요청 및 저장 응답을 정확히 대조하며, 잘못된 Unicode는 INVALID_INPUT으로 중단한다.
지원 Fixture와 다른 수정 사유도 VALIDATION_FAILED다. 임의 새 견적이나 해시를 생성하지 않는다.
상세 검토·Commit 포함/제외 목록은 [최종 QA 보고서](../../docs/P2_AI_Estimator_Agent_최종오프라인QA_김형석_20261203_v0.1.md)를 참조한다.

## 실행

2026-12-04 재현성 보완: `python agent-service/verify_estimator.py --scope product`는 개인정보 원본 없이 제품 검증만 수행하며 원본 감사는 NOT_TESTED다. `--scope references`는 원본 감사, 기본값 `--scope full`은 전체 검증이다. 원본 누락/변조는 전체 FAIL이다. [공식 원본 다운로드·공급 가이드](../../docs/estimator-reference-reproduction-20261204.md)에 따라 원본 바이트 검증과 기존 사본 재현을 수행한다. 기존 원본과 SHA-256 manifest는 변경하지 않았다.

Python 3.12 및 `jsonschema==4.25.1` 환경에서 저장소 루트 기준:

```powershell
python -m unittest discover -s agent-service/tests -v
python agent-service/verify_estimator.py
Set-Location agent-service
python -m estimator.demo
```

`verify_estimator.py`는 전체 로컬 테스트와 6개 데모를 실행하여 새로운 `agent-service/evidence/estimator-<KST timestamp>/`에 `report.json`, `unittest.txt`, `demo.json`을 보존한다. `demo --output <새 경로>`는 기존 파일을 덮어쓰지 않는다.

이번 Windows 환경에는 `python`이 PATH에 없어서 기존 Communication 가상환경의 인터프리터를 **읽기/실행만** 재사용했다. 설치·환경 파일 변경 없음. 루트에서 실제 실행한 명령:

```powershell
$env:PYTHONIOENCODING='utf-8'
& '..\p2-hope-ai-production-manager\agent-service\.venv\Scripts\python.exe' -m unittest discover -s agent-service/tests -v
& '..\p2-hope-ai-production-manager\agent-service\.venv\Scripts\python.exe' agent-service/verify_estimator.py
```

VS Code는 이 Estimator Worktree를 열도록 실행했다. 다른 프로젝트가 없는 환경에서는 위 상대경로 대신 자신의 Python 인터프리터를 사용한다. 개인 경로를 애플리케이션 코드에 넣지 않았다.

## Python 호출

`agent-service`가 import 경로에 있는 환경:

```python
from estimator.contracts import ROOT, load_json
from estimator.mock_backend import MockBackend
from estimator.workflow import Estimator

context = load_json(ROOT / 'fixtures' / 'revised.json')
backend = MockBackend()
result = Estimator(backend).run(context, idempotency_key='mock-run-1')
print(result['status'])
print(backend.count('B15'))
```

`Estimator`는 정확한 `MockBackend` 인스턴스만 받는다. `allow_network=True`, 실제 transport/model 객체는 생성 시 거부한다. DB, HTTP, SDK import 경로가 없고 `.env`를 읽지 않는다. 이 타입 제한은 Python 호출자가 코드를 변조하는 상황의 보안 경계가 아니다.

## 데이터와 권한 경계

- 공식 ProducerOutput은 원본 `references/producer-source.json`으로 검증한다. 현재 공식 Schema의 필수 예비비/Producer Fee 정책은 `pending_review`이므로 실제 ProducerOutput을 받으면 `UNRESOLVED_POLICY / REVIEW_REQUIRED`다.
- 정상 데모는 `source_kind=synthetic_raw_fixture`, `result_version=estimator-raw-fixture-0.1`인 독립 RAW 테스트다. 공식 ProducerOutput을 수정한 것이 아니다. Option/TaskItem/RateRef/CostItem 구조는 공식 원본을 재사용한다.
- `schemas/context.json`은 Estimator 내부 입력이고 Backend 계약이 아니다. 요구사항·이메일 snapshot, 사람 옵션 선택, 명시적 합성 검토 기록 및 대여 조건을 호스트가 제공한다.
- review fixture는 테스트 작성 시 저장한 합성 데이터다. runtime은 검토 기록을 생성하지 않는다. local hash는 공식 Backend canonical hash도, 서명·인증도 아니다.
- `can_submit_estimate=false`는 성공한 Mock 결과에서도 유지한다. GO와 Mock 성공은 제출·승인·고객 동의가 아니다.
- 공식 V0.7 B14/B15 body에 plan/review/option/revision 후보 필드를 추가하지 않는다.
- B15 URL id는 `document_version_id`. 이전 응답의 target_version을 그대로 expected_target_version으로 전달한다.
- 금액은 저장된 Mock 응답만 전달한다. 지원 fixture와 맞지 않는 요청은 거절하고 계산하거나 추정하지 않는다.
- 메모리 Fake의 멱등성은 한 인스턴스 내 동작만 검증한다. 재시작·동시 worker·실제 Backend 멱등성을 보장하지 않는다.

## 파일별 역할

| 파일/폴더 | 역할 |
|---|---|
| `contracts.py` | 원본 Schema, strict integer, 날짜 형식, 중복 JSON 키/NaN 거부 |
| `workflow.py` | 옵션·비용 매핑, 계획 검토 Gate, 정책/단가/일정/장비 검증, 오류 중단 |
| `mock_backend.py` | B13/B14/B15만 제공하는 Fake, 요청 Spy, 고정 응답, 멱등 replay |
| `demo.py` | 6개 독립 시나리오와 실제 호출 횟수 출력 |
| `schemas/` | 내부 context/result와 별도 RAW fixture schema |
| `fixtures/` | 합성 1일/2일/대여포함/대여불명확 계획·검토, 별도 파생 응답 |
| `prompts/estimator_v0.1.md` | 역할·도구·권한·중단 조건. 실제 모델 사용 없음 |
| `references/` | 원본 Producer/OpenAPI/견적 fixture, Git 정책·단가, provenance manifest |
| `../tests/test_estimator.py` | EST-T01~19 및 추가 실패·계약·무결성 테스트 |
| `../verify_estimator.py` | 전체 테스트/데모 실행 및 결과 증거 저장 |

금액 오류에 대한 검증은 원본/파생 fixture 일치 및 응답 schema 검사다. Backend 계산 알고리즘 자체의 정확성과 실제 DB 상태 전이는 NOT_TESTED다.

상세 기술·인계 문서: [기술설계및개발](../../docs/P2_AI_Estimator_Agent_기술설계및개발_김형석_20261203_v0.1.md).
