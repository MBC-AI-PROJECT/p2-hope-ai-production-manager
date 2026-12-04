# PM Orchestrator 구현 계획 — 2026-12-03

사용자 DEVELOPMENT INSTRUCTION V0.1을 구현 사양으로 사용한다. 사용자 지정 방식은 Python deterministic orchestration, offline mocks, 실제 검증 및 보고서 작성이다. 신규 프레임워크·DB·유료 API·commit/push/merge는 범위 밖이다.

## 구조와 선택

- `agent-service/pm_orchestrator/contracts.py`: 확보한 candidate OpenAPI 검증, 요구사항 completeness, 입력 fingerprint. 공식 contract 수정 없음.
- `adapters.py`: 기록만 수행하는 세 Mock Agent, 명시적 입력만 반환하는 Mock Backend, Dispatcher.
- `orchestrator.py`: 05 MemoryRunStore/Principal/canonical_hash 직접 import; PM 로컬 event/state 확장. Event ID와 업무 key 중복 방지 분리.
- `scenarios.py`: 공식 7종 + 별도 합성 성공 fixture, 순차 실행 및 회귀 입력.
- `tests/test_pm_orchestrator.py`: unittest (05 기존 구조 재사용), network/process/DB 금지 guard, 정상/차단/중복/실패 검증.
- `run_offline.py`: 실행 환경, 시간, 실제 counts, event logs 및 테스트 결과 파일 생성.

05 Harness는 Communication 전용이므로 ADAPT 패턴 참조만 한다. MemoryRunStore/Principal/hash는 REUSE, PM rules/dispatcher/gate는 NEW. 05 전체 복사나 공유 코드 변경은 하지 않는다. main에 05가 아직 병합되지 않아 실행 시 명시적인 PYTHONPATH로 05 agent-service를 제공한다.

## 작업

- [x] 테스트 먼저 작성하고 미구현 실패 확인.
- [x] snapshot/answer 연결, 필수 요구사항, planning 상태 확인 후 Producer 1회 배정.
- [x] P00~P06 원본과 EXPECTED 판정 보존, receipt 없는 계획 ID 생성 금지.
- [x] 별도 synthetic 성공 응답을 Project schema로 검증. B29 원본 요청과 request ID, 이전/현재 revision, requirements fingerprint, 현재 plan/review/hash를 모두 검증.
- [x] dispatch exception은 unknown으로 보류하고 자동 재시도하지 않음. cancelled와 closed는 구분.
- [x] 실제 mock 호출 수 집계, negative cases 및 다른 Event ID의 중복 업무 검증.
- [x] CLI evidence 및 로컬/Drive 보고서 저장·readback 검증.

## 검토 초점

서로 다른 프로젝트의 이벤트 ID 충돌, 같은 ID의 payload 충돌, 순서가 뒤바뀐 snapshot, 외부 mutation에 의한 저장 데이터 변경, 성공 후 재전달된 stale 결과를 테스트한다. B29 자체의 revision 증가는 요구사항 변경과 구분한다. 재시작·다중 프로세스 exactly-once는 보장하지 않는다.

