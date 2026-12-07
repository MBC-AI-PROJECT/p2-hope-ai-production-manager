# Negotiator V0.2 내부 Schema 계약 — STEP02-A

2026-12-04. 근거: SOURCE_HANDOVER_20261204/01_NEGOTIATOR_DESIGN_V0.2.md 4–12절. V0.1 및 V0.2 전체를 읽었으며 충돌은 V0.2를 우선했다. 원문 파일과 공식 Backend 계약은 수정하지 않았다. 본 구현은 팀 전체 API 승인이나 운영 승인을 의미하지 않는다.

## 구성과 호출

`schemas/defs.schema.json`에는 공통 primitive, 참조, 내부 객체와 union 등 60개 정의가 있다. 11개 진입 Schema(input, output, context, supporting-record, review, review-binding, handoff, journal, manifest, trust-anchor, run-context)는 공통 정의를 URN으로 참조한다. SupportingRecord는 정확히 8종이며 HumanReviewRecord와 JournalRecord는 Context 밖이다. Journal은 설계에 명시한 6개 논리 Record 중 하나를 검증한다. 별도 envelope를 발명하지 않았다.

`src/negotiator/schema_validation.py`:

```python
validate(name, value, *, openapi_path=None)  # 성공 None, 실패 SchemaError(ValueError)
validate_backend(operation_id, payload, *, openapi_path=None)
```

`name`은 진입 이름 또는 `TypedValue`, `ExecutionTrace`, `BackendRecord`, `ReviewBinding`, `RunRecord` 등 `$defs` 이름이다. 호출자가 value를 이미 파싱했다면 중복 JSON key는 복구할 수 없으므로 원문 파서는 별도 엄격 파서를 사용해야 한다. 여기서는 JSON 타입, 유한 숫자, Unicode scalar, 깊이 32, Draft202012 및 format을 검사한다. 날짜/시간은 timezone 포함 여부와 달력 유효성을 검사하며 datetime 표준 라이브러리 범위 밖의 윤초 표기는 거부한다. 신규 의존성 설치는 없다.

JSON Schema 문서 자체를 다른 검증기에서 사용하려면 `urn:negotiator:defs`와 `urn:negotiator:backend`를 로컬 Resource Registry에 등록해야 한다. Python 검증기는 이를 자동 등록하며 외부 URI 조회를 거부한다. Backend 기본 파일 경로는 모듈 `__file__` 기준 `references/P2_BE_OpenAPI_20261204_v0.12-candidate.json`이다. 테스트용 `openapi_path`를 주입해도 원문 SHA-256이 `7c93c40d85dbbf4ad2bbb2c7b478513a90c9a8435ac8e044a5fa56a43b5dc7b8`와 일치해야 한다. 모든 Backend `$ref`는 로컬 JSON Pointer만 허용한다. 파일 누락·Hash 불일치 시 자동 다운로드나 다른 버전 대체를 하지 않는다.

## Backend 응답 대응

| operation | 공식 components/schemas |
|---|---|
| B04 | Success_ProjectDetail_ |
| B06 | Success_Page_Email__ |
| B16 | Success_Page_Estimate__ |
| B17 | Success_EstimateDetail_ |
| B21 | Success_Page_Approval__ |
| B12 | Success_SearchResponse_ |
| candidateProductionPlanList | Success_Page_PlanReceipt__ |
| candidateProductionPlanDetail | Success_PlanDetail_ |

BackendRecord의 operation과 response_schema는 같은 분기에서 고정한다. payload는 공식 `$ref`를 그대로 해석한다. 내부 객체의 `additionalProperties:false`를 공식 payload에 덮어쓰지 않는다. B12 score는 number [-1,1]이며 0.875가 정상이다. 이 표는 Mock 검증 대상이며 API 실행 Allowlist가 아니다.

## 엄격성 및 업무 검증 경계

모든 내부 객체는 추가 필드 금지이며 명시된 필드는 모두 required다. `T?`는 필드 생략이 아닌 null 허용이다. ResponseInput 메시지/관측, pending 승인/리뷰, open/resolved 조건, approved 정책, provenance 원래 실행 ID 묶음, ReviewBinding 본문/관측 상호 배타 조건을 검사한다. TypedValue는 money/count/date/text/percent/unlimited의 strict union이다. ID/참조 배열 중복을 거부한다.

Schema는 실제 승인, Hash 일치, 같은 project/문서버전, SourceSpan 원문 일치, 참조 graph cycle, 최신 목록 완전성, Handoff dependency 및 의미 검증을 대신하지 않는다. 해당 사항은 업무 검증 계층 책임이다. Manifest의 VERIFIED 필수 원본 메타데이터 형태는 검사하지만 TrustAnchor 승인이나 실제 파일 Hash 일치를 Schema 통과로 주장할 수 없다. 입력 1MiB/Context 10MiB 바이트 제한은 파일 파서 계층 책임이다.

## 실제 검증 기록

- 구현 전: `test_schemas` import FAIL — schema_validation 모듈 부재(기대 실패).
- 초기 구현: 3 PASS.
- 확장 테스트: 13개 중 TIME timezone 테스트 1 FAIL. 기본 FormatChecker에 선택 날짜시간 의존성이 없는 환경에서 검사가 생략됨을 발견했다.
- 수정: 표준 라이브러리 기반 RFC3339 검사 등록. 13 PASS.
- 최종 확장: 17 PASS (2026-12-04, 0.645초). Python `-B`, 기존 `.venv`, 외부 서비스 연결 없이 실행.

범위: 수량/금액 타입, 유한 숫자, 텍스트/날짜/시간/ID/Pointer 경계, nullable 필수, 조건부 null, 8종 envelope discriminator, 참조 중복, 원래 실행 ID 묶음, 모든 내부 객체 strict/required, 모든 내부 Schema와 모든 공식 components의 metaschema 검사, B12 소수와 추가 필드 원형 규칙, operation/schema 대응, 원문 변조 및 미지원 operation 거부.

실행 (Repository root):

```powershell
$env:PYTHONPATH='agent-service/negotiator/src'
& agent-service/.venv/Scripts/python.exe -B -m unittest discover -s agent-service/negotiator/tests -p test_schemas.py
```

생성 소스는 `tools/build_schemas.py`이며 승인된 Schema 변경 시 이 파일을 수정하고 생성 결과와 diff를 함께 검토한다. 이 스크립트는 자기 모듈 상대 경로의 내부 Schema만 생성하며 공식 원본은 읽거나 쓰지 않는다.

미실행/범위 밖: 전체 NEG-T01–42 업무 시나리오, live Backend/LLM/API 연동, 실제 승인, Drive 저장, Git commit/push 및 팀 재현 검토. 이 단위 테스트 결과를 프로젝트 전체 DONE으로 표현하지 않는다.

추가 계약 확인: JSON Schema Draft202012 `integer`는 수학적 정수이므로 JSON `1.0`도 허용하며 `1.1`/boolean은 거부한다. 값 변환은 수행하지 않는다. DATE도 선택 의존성 없이 ISO 형태와 `date.fromisoformat` 달력 검증을 명시 등록했다. 시간대 offset은 시간 00–23, 분 00–59 범위를 검사한다.

최종 추가 경계 테스트 포함 결과: 19 PASS (2026-12-04, 0.595초). 윤년/잘못된 날짜/잘못된 offset/수학적 정수 표현을 추가 확인했다.
