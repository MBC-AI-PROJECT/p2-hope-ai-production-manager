# P2_테스트_Communication_Agent_실제쓰기검증_김형석_20261203_v0.1

상태: REVIEW_REQUIRED. 실제 사용자 TEST DB의 Agent 경유 검증(C)은 NOT_TESTED.

| 검증 | 결과 | 범위 |
|---|---|---|
| A Backend 직접 HTTP | PASS, 1 test, 11.39초, exit0 | 원본 인계 테스트 + 공식 임시 schema + 독립 PostgreSQL17 클러스터 |
| B Agent 합성 HTTP | PASS | AgentService → Harness → Adapter → 합성 loopback HTTP. 실제 DB 없음 |
| C Agent 실제 TEST Backend | NOT_TESTED | 로컬 비공개 입력 필요 |
| D 유료 LLM | NOT_TESTED, 호출0 | 승인 범위 밖 |
| 공식 준비 테스트 | PASS, 5 tests, 12.09초, exit0 | 독립 임시 클러스터. 기존 TEST public 준비 결과 아님 |

A에서 B41/B04/B06, 인증401/403, B07 1→2와 stale409, B08 두 요청·한 초안, B09,
DEMO-AGENT 감사 actor 및 승인·발송0을 원본 테스트 assert로 검증했다.
원본 테스트가 출력하지 않는 실제 임시 schema 이름·request_id는 수집하지 않았으며 임의로 채우지 않는다.
Backend 담당자의 과거198 PASS와 이번 실행1+5 PASS는 별개다.

PostgreSQL18 첫 실행은4 PASS/1 ERROR/exit1/2.43초. 필수 postgres.bki 부재를 확인하여 설치가 완전한17.11로 실행했다.
DEV/RESTORE 및 기존 TEST public에는 연결하지 않았다. 원본 Backend 코드와 공통 fixture를 수정하지 않았다.

신규 정책·HTTP·runner 테스트는 기존 테스트와 함께 실행한다. 최신 전체 수량과 원문 링크는
[연동보고서](COMMUNICATION_REAL_TEST_BACKEND_2026-12-03.md) 및 [실행 증거](COMMUNICATION_TEST_EVIDENCE_2026-12-03.md)를 따른다.
Mock/합성 검증을 실제 PostgreSQL 결과로 합산하지 않는다.

## 실제 사용자 TEST 실행 시 확인할 사항

로컬 runner는 공식 prepare_test dry-run의 정상 결과만 받아 필요할 때 승인된 apply를 실행한다.
공식 런처 자식 프로세스, HEAD, 실제 서버 PID/시작시각, PostgreSQL socket client_port와 pg_stat_activity,
실제 DB명/사용자/public, DEMO-AGENT 활성·role을 확인하고 매 요청 전에 재확인한다.
실제 설정 검증은 변경 없는 공식 런처를 직접 기동한 호스트와 DB 연결 대조에 근거하며,
임의의 기존 서버·사용자가 작성한 JSON 증명서는 받지 않는다.

정상 B08 첫201 응답을 테스트 hook에서 한 번 유실시켜 저장상태 unknown을 만든다.
기존 G03/checkpoint로 같은 본문·키를 재전송한 뒤201 두 건, DB 초안 증가1건을 따로 확인한다.
완료된 checkpoint를 초기화하지 않는다. B09의 ID/버전/hash/본문·미승인 상태와 감사 request_id를 대조한다.

B07 변경 없음이면 skipped를 유지한다. 변경을 만들기 위한 fixture 수정은 하지 않는다.
public에서 B07 실제변경 및 Agent 경유 stale409는 해당 조건을 확보하기 전 REVIEW_REQUIRED다.
최종 run의 WORKFLOW_REVIEW_REQUIRED는 전체 intake 성공이나 승인 완료가 아니다.

실제 runner의 대화형 전체 실행·프로세스 검증·기존 TEST public DB 감사는 아직 NOT_TESTED다.
