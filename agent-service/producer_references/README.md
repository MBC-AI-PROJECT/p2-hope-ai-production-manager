# 공식 원본 참조 — 수정 금지

2026-12-03 수업용 Google Drive 연결에서 원본 bytes를 받아 저장했다.
이 디렉터리는 Agent 오프라인 검증의 고정 참조다. 공유 API 계약을 새로 정의하지 않는다.
원본 안의 EXPECTED / NOT_TESTED 표시는 변경하지 않았으며 새 실행 증거는 ../evidence/에 있다.

| 로컬 파일 | 공식 Drive 원본 | SHA-256 |
|---|---|---|
| producer-original.json | https://drive.google.com/file/d/1E-hDH416yFO4ubDk3z9OJq7jF-VwfsUM/view | a03b7e48fcf87d3eb6fc52c83e9325e6efca10b72239af0b40c7b9304b4c3f04 |
| preview-expected.json | https://drive.google.com/file/d/1V1iz4hyagwLD63IIRpd7f3fIn4zEq4Vi/view | 6023450b48f8ff1c84dfb61260e2fa045e70d3fad60367475fac706237a460cf |
| plan-expected.json | https://drive.google.com/file/d/1qzwo8GiUL90QmITORmFrMyKIg5or2Ux7/view | a9ed3b172368abb5d03745438e2fb896d6280c58835d5fd4f4c1e27290660037 |
| openapi-v0.8-candidate.json | https://drive.google.com/file/d/1156971cAmQMu_ve0sFIT1vYU25HV3hgq/view | 206d488a2808245bd2744624d5d1ffcfbf65fabefa650831c1f94f586ea42380 |

Backend 고정 commit: 1eb00177a11a8fde22b75410d0d1b9bd20926a42.
비교 경로: tests/producer-v0.1-preview-expected.json, docs/production-plan-expected.json,
docs/openapi-v0.8-candidate.json. 세 파일 모두 JSON 구조/값이 일치한다.
Preview는 bytes도 같고, Plan/OpenAPI는 bytes 해시가 다르나 JSON 구조/값은 같다.
고정 commit bytes SHA-256:

- Plan: dad0850dca47c5ba7b5784de3324de8d30b4ff622efe481a615cab84cb9c7bcb
- OpenAPI: 52b146ac9651303a974dfa418fabad966390d32547a48a121cdd0da03ec403ff

OpenAPI 파일 버전 V0.8 Candidate, openapi=3.1.0, info.version=0.3,
응답 meta.schema_version=1.1은 서로 다른 버전 식별자다. 공동 승인 완료를 뜻하지 않는다.
Producer 원본 해시는 Preview의 upstream_sha256과 일치한다.
검증 실행기는 매번 원본 해시/고정 commit JSON 구조 일치를 재확인한다.
