# Canonical Hash 검증 — 2026-12-04

최종 재현 명령은 상위 README의 테스트 runner를 따른다. 테스트가 src 경로를 직접 등록하므로
현재 별도의 PYTHONPATH 설정은 필요 없다. 아래 단계별 실행 기록은 개발 이력으로 보존한다.

설계 근거: `SOURCE_HANDOVER_20261204/01_NEGOTIATOR_DESIGN_V0.2.md` 4·9·12절. 기존 `rfc8785==0.1.4`를 사용했으며 재설치하지 않았다. 일반 JSON key 정렬로 JCS를 대체하지 않는다.

`canonical_hash(purpose,payload)`는 `canonicalization_version=jcs-rfc8785.v1`, 고정 `purpose`, `payload` 객체를 RFC 8785로 직렬화한 UTF-8 바이트의 SHA-256이다. 용도는 request/context/record/manifest/review_binding/proposal/result만 허용한다. 배열 순서는 보존하며 임의 집합 정렬을 하지 않는다.

`strict_loads`는 중복 key, NaN/Infinity, 비유효 UTF-8·surrogate, 정수 token/Python int의 안전 정수 범위 초과, overflow, nonzero decimal이 float 0으로 소실되는 underflow를 거부한다. float에는 RFC 예제 `1E30`을 허용한다. 소수·지수 token 중 정수 값이 float 왕복 decimal 표기에서 달라지는 `9007199254740993.0`은 정수 정밀도 손실로 거부한다. 금액 범위는 별도 Schema가 제한한다. IEEE 754 표준 반올림은 사용하므로 일반 소수의 이진 변환을 정확한 decimal 보존으로 주장하지 않는다. 표현 가능한 subnormal `5e-324`는 허용한다. 기본 JSON은 1 MiB, 중첩 container 32개로 제한한다. Context 파싱은 명시적으로 `max_bytes=CONTEXT_MAX_BYTES` (10 MiB)를 전달한다. Canonical Hash도 context 10 MiB, 기타 1 MiB의 payload 직렬화 크기 제한을 적용한다.

`body_hash(str)`는 trim·개행 변환·Unicode normalization 없이 UTF-8 바이트를 해시한다. `raw_sha256(bytes)`는 원본 바이트만 받는다. 두 함수는 내부 envelope 해시 또는 Git Object ID와 별개다.

`record_hash(record)`는 최상위 `record_hash` 자기 필드만 제외한다. SupportingRecord는 이 투영을 사용한다. BackendRecord에는 자기 record_hash가 없으므로 전체 Record를 결합한다. `payload_canonical_hash`는 `canonical_hash('record',payload)`이고 BackendRecord 전체 해시에 포함된다. Backend `content_hash`는 보존하며 독자 재계산하지 않는다.

`request_hash(input)`는 최상위 run_context_id/idempotency_key 및 trace의 run_id/request_id/analysis_id만 제외한다. project/event/revision/baseline/as_of/context/manifest와 나머지 업무 필드를 모두 보존한다. 원본 객체를 수정하지 않는다.

실행: 프로젝트 루트에서 `$env:PYTHONPATH='agent-service/negotiator/src'` 설정 후 기존 가상환경 Python으로 `-B -m unittest discover -s agent-service/negotiator/tests -p test_canonical.py`.

TDD 최초 RED: 모듈 미구현으로 ImportError 1건. 최초 GREEN: 7 tests PASS. 추가 독립 envelope 바이트·Unicode·용량 테스트 포함 10 tests PASS 후 RFC 전체 숫자 예제의 1E30 제한 문제를 회귀 RED로 확인하고 수정했다. 최종 11개 Canonical 테스트 결과를 통합 보고서에도 기록한다. 의존 라이브러리 별도 19개 검증은 이 제품 테스트 개수에 합산하지 않는다. 이 테스트는 전체 NEG-T33 및 42개 업무 QA 완료 주장이 아니다.
