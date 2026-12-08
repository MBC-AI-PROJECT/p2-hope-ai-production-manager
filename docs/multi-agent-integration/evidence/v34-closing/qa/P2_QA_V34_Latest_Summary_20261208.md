# V3.4 최신 System QA 결과 요약

2026-12-08 KST · 문서 정리 범위 · 15:00 DEVELOPMENT FREEZE

**최종 gate: REVIEW_REQUIRED / 제품 Release NOT READY.** 사용자 확정 범위는 담당자 전달용 패치 준비다. Frontend 담당 강신영 협의, 담당자 반영, 수정 후 집중 브라우저 검증이 대기 중이다. 동결 시각은 자동 적용 권한이 아니며 미완료 항목은 이월한다.

## Evidence scope

이 문서 작업은 저장 증거 정리만 수행했다. 신규 시험·HTTP·전체 QA 재실행은 0이다. 아래 실제 실행은 이미 저장된 관측이며 이번 문서 작성의 신규 실행으로 합산하지 않는다. [기계 판독 요약](P2_QA_V34_Latest_Summary_20261208.json), [브라우저 결과](../BROWSER_BASELINE.md), [V3.4 HANDOVER](../HANDOVER.md)를 함께 참조한다.

| 구분 | 증거 및 결과 | 한계 |
|---|---|---|
| 저장된 실제 HTTP | 12:34 KST B04/B17/B21 GET: PRJ-001 estimating/revision4, 견적 4,912,600원/draft, 기존 Approval approved. 견적 결합 및 기존 프로젝트·견적·승인 기준 기록 일치 | B20 재실행 없음. 문서 draft와 별도 Approval approved를 구분. 업무 완료 아님 |
| 저장된 기존 run 조회 | 5173 → 8010 result GET HTTP200 / REVIEW_REQUIRED / process-local. 새 run 생성 없음 | 공개 응답 diagnostic_handoff 없음. 내부 last_result.flow를 공개 응답으로 대체 금지 |
| 과거 브라우저 재사용 | 읽기 조회 부분 통과, 기존 캡처 6장 보존 | 당시 실제 승인 UI 및 Handoff 미확인. 후속 HTTP가 수정 후 브라우저 검증을 대신하지 않음 |
| 정적 계약 재사용 | Main V0.16 대비 V0.15 기존 40 경로·155 공통 schema 변경/삭제0, Integration V0.14 기존 38 경로·150 공통 schema 변경/삭제0 | V0.16 runtime 성공 아님. 중첩 집단 합산 금지 |
| 후보 검증 재사용 | TypeScript app/node overlay noEmit, 승인 결합·누락/중복/불완전/불일치 거절, Handoff scope/read-only/미제공 처리, Header 매핑 PASS | 제품 미적용 후보 검증. 브라우저 E2E 아님 |
| 후보 projection 재사용 | allowlist, 추가 payload 제거, invalid/missing 제외, bool count 거절, syntax PASS | 순수 함수 검증, Agent 실행 아님 |
| 별도 환경 보고 | Backend 담당 245 PASS 및 격리 복원; 중앙 전달 PR #7 MERGED / Main CI #15 SUCCESS | 현재 환경 재현·CI 재실행 없음. QA 집계에 가산 금지 |
| 미검증 | 패치 반영 후 브라우저 E2E·최종 캡처, 공개 실제 Handoff, 전체 7-Agent live 업무 E2E | 고객 수락·계약·청구·결제·업무 완료 주장 불가 |

Main `4b09f114a77931dd5e5a3f3b1cda16464378aee1`, Integration `f4f1d1108175e0438605cd47476539c2efd5c86f`, merge base `31f0501d5ec910eb5283b518d8107d46458c52c9`. 고유 commit 7/2, 공통 변경 README.md. V0.15 대비 신규 Analytics 경로 2개는 정적 관측이며 flag/token 활성화 근거가 아니다.

현재 진단의 PM integration_fixture → 로컬 Verification 진단 → Negotiator 읽기 전용 인계 준비 → Finance 후보 준비는 제한된 진단 범위다. Communication/Producer/Estimator 및 계획·정책·B18 등 과거 근거 재사용을 fresh 업무 실행으로 표현하지 않는다.

## 기존 QA 결과 보존

[기존 V0.2 Matrix](QA_BASELINE_NOTE.md) 88개는 역사적 기준으로 보존: PASS15 / FAIL0 / REVIEW_REQUIRED30 / NOT_TESTED43. BLOCKED31 / DEFERRED12는 NOT_TESTED 분류이며 추가 Test ID가 아니다. PASS15도 당시 HTTP10 + Mock3 + 재사용 Mock2의 제한된 결과다.

V3.4 보충 증거는 기존 행 전체 기대값 재판정이 아니다. INT-T26의 브라우저 부분 관측, INT-T27의 process-local 진단, SYS-R02/05/06 GET, AUD-T07/08 정적 계약은 보충 근거로만 기록하며 전체 PASS 승격·Matrix 재계산을 하지 않는다. E2E-001~004 전체 workflow NOT_TESTED/BLOCKED 유지. 과거 '브라우저 대기' 기록은 당시 상태이며 최신 상태는 부분 통과 + 수정 후 검증 대기다.

## 최종 gate

| Gate | 현재 판정 | 후속 조건 / 담당 |
|---|---|---|
| B04/B17/B21 baseline | 저장 HTTP 범위 확인 | 상태 변경 시 해당 범위 재확인 |
| Main 계약 | 정적 확인 | V0.16 runtime 별도 근거 / Backend |
| 최소 패치 후보 | 집중 검증 완료, 미적용 | 원본 hash 대조 후 담당자 검토 |
| Frontend 반영 | 강신영 협의 대기 | 사용자 확정 패치 준비 범위 유지 |
| 수정 후 브라우저·최종 캡처 | 미실행 | 담당자 반영 후 제한된 조회 검증, 기존 6장 보존 |
| 실제 공개 Handoff | 미제공·미검증 | 현재 run에 필드 없음. 과거/합성 결과 대입 금지 |
| 전체 업무 E2E / Release | NOT READY | live 연결·지속 Run/Event·후속 업무 경계 별도 검증 |

[보존 확인](../final-preservation-check.json)은 제품 소스 6개·기존 캡처 6개 불변 및 patches_applied=false를 기록한다. 이 문서 정리에서는 제품코드·DB·서버·환경·Git 변경 없음. feature/ai-multi-agent-integration 기존 미커밋 보존, Commit/Push 별도 승인. 새로운 최종 브라우저 캡처 없음.

## 직접 근거

- [정적 호환성](../static-compatibility.json)
- [Fresh GET 저장 결과](../fresh-readonly-summary.json)
- [기존 8010 공개 응답](../existing-8010-response-summary.json)
- [후보 집중 검증](../focused-check-results.json)
- [후보 projection 검증](../projection-check-results.json)

## 추가 전달 증거 — 후보 service 직렬화 연결

병렬 담당자가 새로 실행한 [serialization-results.json](../projection/serialization-results.json) 및 [최소 범위 검토](../projection/MINIMUM_SCOPE_REVIEW.md)를 보충한다. 이는 기존 순수 projection 검사의 반복이 아니라 합성 executor를 주입한 in-memory service start/ASGI GET 직렬화의 신규 6개 assertion 그룹 PASS다. 이 요약 담당자의 시험 재실행은 여전히 0이며 6개 그룹을 기존 88개 Test ID나 과거 method 수에 합산하지 않는다.

검증 범위는 기존 host workspace 동등, 직렬화 allowlist, facade 승인·host payload 보존, run별 snapshot 격리·owner403, bool/count 경계에서 필드 생략·host 상태 불변, document project guard다. 네트워크·listener·DB·실제 PM factory/readonly flow 실행은 없다. 합성 승인값과 금액은 실제 B20/B21 증거가 아니다. projection은 host 진단 주장의 정제이며 독립적인 업무 완료 증명이 아니다. 후보 연결 범위 PASS만 보충하고 제품 미반영, 실제 공개 Handoff 미제공, 최종 브라우저 검증 대기 및 Release NOT READY 판정은 유지한다.
