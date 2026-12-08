# 로컬 Frontend 읽기 전용 브라우저 E2E 결과

검증일: 2026-12-08 (Asia/Seoul)
판정: 부분 통과. 실제 승인 결과와 실제 Agent Handoff 검증은 UI 연결 부족으로 미확인.

## 범위와 조작
- frontend 전용 Chrome 창 하나만 캡처·조작. 다른 Chrome 창은 대상 식별용 창 제목 목록 외 열람·조작하지 않음.
- 로컬 127.0.0.1:5173 화면의 메뉴 이동, 스크롤, Backend 조회 모드 및 명시된 읽기 전용 조회 버튼만 사용.
- PRJ-001 최신 조회 및 preflight는 process-local 진단 결과를 생성. 화면에는 업무 쓰기 없음, 사람 승인 실행 없음으로 표시됨.
- 저장·승인·반려·상태 변경·발송·재실행 버튼을 사용하지 않음. DB 직접 비교나 네트워크 요청 감사는 수행하지 않아 무변경 판정은 조작 범위 및 UI 증거에 한정.

## 확인 결과
| 항목 | 관측 결과 | 판정 |
|---|---|---|
| 업무 상태 | PRJ-001 estimating / revision 4. Reader preflight와 Backend 프로젝트 상세가 일치 | 통과 |
| 데이터 성격 | Backend 조회 결과에도 synthetic / 합성 데이터 표시. 실제 고객 운영 데이터라는 의미는 아님 | 확인 |
| 견적 | B17 조회 총액 4,912,600 KRW, 문서 version 1, draft | 통과 |
| 예산 | 프로젝트 상세 예산 5,000,000원. 견적 총액과 별개 | 확인 |
| 진단 | REVIEW_REQUIRED / HUMAN_REVIEW_REQUIRED. 요청·관측 revision 모두 4 | 통과 |
| G02 표시 | failed / human_review_boundary / WORKFLOW_REVIEW_REQUIRED. 읽기 전용 서비스의 검토 경계이며 전체 업무 실패로 단정 불가 | 확인 |
| 승인 결과 | B17 화면은 내부 승인 기록을 실시간 조회하지 않음. 기존 B20 승인 여부를 false로 재판정하지 않는다고 명시. Approvals는 UI MOCK | 실제 결과 미확인 |
| Agent Handoff | Agent Logs 및 상세는 합성 시연. Waiting for human, 사람 확인 또는 후속 단계 대기 표시. 실제 실행 기록·산출물 참조 연결 없음. 확인한 화면에서 실제 Agent Handoff 표시/기록을 찾지 못함 | 실제 Handoff 미확인 |
| 계약 | Backend 프로젝트 상세에 계약 정보 없음 | 확인 |

## 발견 사항
1. /agent-log/reader-preflight 본문은 동작하지만 상단 제목이 Page not found로 표시됨.
2. Reader preflight의 실제 Backend 조회 본문과 상단 UI MOCK 표시가 혼재하여 발표 시 데이터 출처 설명 필요.
3. 메뉴 이동 후 이전 스크롤 위치가 남아 일부 페이지 제목·소개가 상단 고정 헤더 아래 잘려 보임.
4. Estimates 목록의 12,000,000원은 고정 합성 표시값이며 B17 조회 금액과 혼용 금지.
5. 이 검증은 조회 흐름의 브라우저 E2E이며 승인 실행·업무 완료·Agent 간 인계 전체 흐름의 성공을 입증하지 않음.

## 발표용 화면 캡처
원본 화면의 픽셀을 자른 PNG입니다. 생성형 이미지나 값 재작성은 사용하지 않았습니다. Chrome 주소창·프로필·북마크와 내부 문서 ID/hash/run ID/idempotency key는 캡처 영역에서 제외했습니다. PRJ-001, 업무 상태, 요청된 견적 금액 및 합성 데이터 표시는 유지했습니다.

- 01-project-status.png: Backend 조회·합성 데이터, estimating, revision 4, 상태 변경 비활성화
- 02-estimate-total.png: B17 실제 조회 견적 총액
- 03-estimate-approval-boundary.png: draft 및 내부 승인 미조회 안내
- 04-review-required.png: 검토 경계·revision 일치·업무 쓰기 없음
- 05-approvals-mock.png: 승인 화면의 합성 시연 및 실제 처리 미연결 안내
- 06-agent-human-wait-mock.png: Agent 사람 확인 대기 시연. 실제 Handoff 증거로 사용하면 안 됨

발표 표현 권장: “합성 프로젝트의 Backend 읽기 전용 연결로 상태와 견적을 확인했다. 실제 승인 결과 및 Agent Handoff는 현 UI에서 미확인이다.”

## V3.3 / V3.4 후속 확인 — 기존 캡처 보존

2026-12-08 12:34 KST B04/B17/B21 직접 GET에서 프로젝트 estimating / revision 4, 견적 4,912,600원 / draft, 기존 내부 Approval approved를 확인했다. 기존 프로젝트·견적·승인 기록과 일치한다. 이는 앞선 브라우저 캡처에서 승인 상태를 확인하지 못했던 한계를 보완하는 HTTP 증거이며, 수정 후 브라우저 E2E 통과는 아니다.

Main 4b09f114a77931dd5e5a3f3b1cda16464378aee1에 대한 정적 비교: V0.15의 기존 40개 경로·155개 공통 Schema 변경/삭제 0, 신규 Analytics 경로 2. Integration f4f1d1108175e0438605cd47476539c2efd5c86f의 V0.14 기준 기존 38개 경로·150개 공통 Schema 변경/삭제 0. 공통 Merge Base 31f0501d5ec910eb5283b518d8107d46458c52c9, 고유 commit 7/2, 공통 변경 파일 README.md. Backend V0.16 실제 실행 성공을 의미하지 않는다.

PR #7 MERGED·Main CI #15 SUCCESS는 중앙 Chat의 독립 검증 전달 사항이다. Backend 담당자 245 PASS·격리 복원은 별도 환경 보고로만 기록했다. 현재 Backend V0.15와 Integration 변경사항을 유지했다. Analytics Flag/Token은 활성화하지 않았다.

사용자 지시에 따라 전달용 최소 패치만 준비했다. 제품 코드 미반영, 수정 후 브라우저 E2E 및 최종 캡처는 대기한다. 기존 캡처 6장은 보존했다. 상세 원인·패치·검증 근거와 담당자 인계는 [V3.4 HANDOVER](HANDOVER.md)를 참고한다.
