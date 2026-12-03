# Producer Phase B 구현 기록 — 2026-12-03

범위: 사용자 Phase B #01 지시에 따른 순수 SavePlan Mapper 및 오프라인 경계 검증.
현재 worktree feature/ai-producer-agent / 290525d572d3b1d772cf35f416984629aa52fec4 유지.
공식 저장소의 연결 worktree이며 브랜치 전환/병합/commit/push 없음.

## 결정 기록

- 05 기준 1b6b6a7a78b708c55d0826d1711cca659c908c93의 communication_agent.py,
  agent_runtime.py, model_adapter.py를 같은 상대 경로에 원본 bytes 그대로 재사용한다.
  현재 worktree에는 .gitkeep만 있었으며 기존 구현을 변경하지 않는다.
  validate, canonical_hash를 재사용하고 Fake/Principal/MemoryRunStore 가능 범위를 확인한다.
- BackendAdapter는 B04~B09 및 Communication subset 전용이므로 변경하지 않는다.
  httpx2.MockTransport로만 작동하는 테스트 지원 코드를 별도로 사용한다.
- Producer Mapper는 입력/출력 원본 Schema와 V0.8 SavePlan Schema를 검증하고
  project/revision/snapshot/registry 일치를 검사한다. HTTP/인증/저장/상태 전이 없음.
- 원본 7종은 preview 전용이다. 합성 ProducerResult로 변환하거나 근거를 승격하지 않는다.
- 합성 B29 후보는 PM/Harness 인계용 순수 함수로 제한한다. 외부 제공 검토 응답과
  detail의 검토 연결, 저장 receipt, 최신 버전 및 revision 정보를 대조한다.
  최신 버전 정보는 호스트 입력이며 없으면 차단한다. 실제 서버 최신성/ACL 보장은 아니다.
- 검토 생성/전이/견적은 오프라인 실행 경계에서도 허용하지 않는다.
- fixtures는 Drive 원본 bytes를 agent-service/producer_references에 보존한다.
  공통 schemas/fixtures, Backend, 환경 설정, 의존성은 변경하지 않는다.

## 실행 순서

1. 공식 원본 및 고정 커밋 대조, 해시 기록.
2. 원본 7종 매핑 비교와 합성 승인 연결/부정 테스트를 먼저 작성하여 실패 확인.
3. 순수 Mapper, 계약 검증 및 오프라인 Mock 실행 구현.
4. 신규 테스트 실제 실행 및 report.json/호출 기록 저장.
5. 기술 문서와 일지에 실제 결과, 미검증 항목 및 재현 명령 기록.

기존 Python 3.12.10 가상환경 재사용. sandbox 계정은 원본 Python을 찾지 못해
동일 인터프리터 실행에만 escalation 적용. 설치 및 환경 설정 변경 없음.
Drive 큰 JSON 전송은 도구의 64000-byte 한도로 분할 전송 후 SHA256 검사.
계약은 Candidate이며 공동 승인으로 표시하지 않는다.
