# DAY06 Development Log follow-up v0.2

Preserves the historical System QA v0.1 below; adds independent BERT results without revising QA88 judgments.

# Daily Development Log — System QA

2026-12-08 · TEAM HOPE · 김형석 · AI PRODUCTION MANAGER

## 목적

전날 STEP00~05의 88개 Test ID 설계를 이어 독립 QA 1차 검증과 인계를 수행했다. 제품 개발 완료나 전체 E2E PASS가 아니라 검증된 범위·미검증 범위·차단 사유를 증거와 함께 관리하는 것이 목적이다.

## 진행 과정과 AI 협업

김형석이 단계별 권한과 금지사항을 제시하고 Codex가 기존 문서·소스·증거를 대조했다. 제품 코드 개발은 하지 않았다. STEP06-A는 사전검토, B1은 승인된 읽기 전용 실행, B2는 정적 검토와 기존 증거 대조, B3는 지정된 Mock4개, B4~STEP09는 E2E 준비·88개 Matrix·결함/재시험·Release Readiness·최종 인계 문서화로 진행했다.

AI가 작성한 판단은 실제 증거 범위로 제한했다. 정적 검토·Mock·실제 HTTP·재사용 증거·개발자 보고를 구분했고 사람이 부여한 실행 범위를 확장하지 않았다. 실제 Human Approval을 대신 실행하지 않았다.

## 시험 결과 — 10:48 KST 최종 기준 고정

| 항목 | 결과 |
|---|---|
| 전체 ID | 88, 누락0·중복0 |
| 최종 판정 | PASS15 / FAIL0 / REVIEW_REQUIRED30 / NOT_TESTED43 |
| PASS 구성 | 과거 실제 HTTP10 + 신규 Mock3 + 재사용 Mock2 |
| B1 실제 읽기 | 13 ID, GET44, PASS10·REVIEW_REQUIRED3 |
| B3 신규 Mock | INT-T07/INT-T08/REF-06 범위 한정 PASS, INT-T25 REVIEW_REQUIRED |
| 기존 증거 | B2 6개 검토 + SQA-014/SQA-017 재사용, 신규 실행과 분리 |
| 정적 검토 | 20개; Runtime PASS 합산0 |
| 실행 관리 | BLOCKED31 / DEFERRED12 |
| E2E-001~004 | BLOCKED / NOT_TESTED |
| 신규 확정 결함 | 0 |

Independent QA First-Pass: LOCAL COMPLETED. Preliminary Presentation: 저장 증거 기반 조건부 가능. Full Product Release: NOT READY. 공식 Drive 저장 및 필요한 팀원 검토 전 공식 DONE을 선언하지 않는다.

## 문제·대응·제한

- Backend PID 변경을 관측했다. 과거 B1 OpenAPI 구조 일치를 현재 실행 Source Commit 증명으로 확대하지 않았다.
- Integration HEAD31f0501에는 미추적 구현이 있으므로 실제 파일 SHA-256 Manifest로 보완했다. Backend/Main 기준은 fb8a846이다.
- LOCAL DB fixture는 생성·Migration·Seed·DROP SCHEMA·서버 종료를 포함하므로24개 후보를 차단하고 승인·격리·정리 조건을 인계했다.
- Producer–Estimator Native 계약, 실제 사람 승인, Frontend–Agent 연결, 전체 E2E와 Offline Demo는 미완/미검증이다.
- 별도 V2.7 RAG HTTP200은 검색 응답 복구 증거다. 필요한 POL-01 미확보에 따른 업무 차단은 유지했다.
- Producer Live 실패를 Mock 성공으로 바꾸지 않았다. Prompt Injection은 제한된 두 경계만 확인해 REVIEW_REQUIRED를 유지했다.
- 문서 생성 도구의 구문·경로 문자열 문제를 QA 폴더 안에서 수정하고 최종 UTF-8·수치·ID·해시를 확인했다. 제품 변경은 없었다.
- 기존 step06b2_document_review.py는 문서 조립 도구이며 직접 재실행 시 일부 JSON을 먼저 쓸 수 있다. 원본 보존을 위해 현재 폴더 재실행 금지와 해시 기반 재현 확인 방법을 최종 인계서에 기록했다.

## 담당자별 후속

| 담당 | 후속 작업 |
|---|---|
| Backend 이진욱 | 실행 cwd/loaded source 증명, LOCAL TEST 격리·setup/teardown 범위, POL-01·승인 Version/Hash 검증 |
| 김형석·14번 Integration | Native Handoff 계약, source freeze, 실제 receipts·권한 연결, Producer Live 실패 원인 |
| Frontend 강신영 | Agent 연결·인증 proxy·Reference/출처 UI·실제 표시 검증 |
| 팀/중앙 BRAINSTORM #05 | 문서와 evidence 검토, 발표 범위 확정, 공식 저장·팀원 검토 기록 |
| 강사/팀 | 공식 과제 대체·면제 여부의 명시적 승인 확보; 제품 QA88과 주장30종 팩트체크 구분 |

## 공식 저장 작업

수업 계정 dominickim77@gmail.com. 공식 07_테스트_검증 아래 17_SYSTEM_QA_TEST_CASES 폴더에 QA 문서·스크립트·보안 처리된 증거·Source/SHA manifest를 저장하는 작업을 진행한다. 이 일지는 공식 03_Daily_Development_Log에 원본 Markdown으로 저장한다.

이번 저장 단계는 추가 제품시험·DB 접속·제품 수정·서버 조작·환경 변경·Git 쓰기·WBS 변경·공유 권한 변경을 포함하지 않는다. 기존 파일 삭제·이동·덮어쓰기 없이 신규 파일로 저장한다. 실제 저장 성공/실패·파일별 링크·검증 결과는 별도 Publication Inventory에 기록하며 업로드 시도 자체를 성공으로 간주하지 않는다.

로컬 산출물은 공식 Workspace의 17_SYSTEM_QA_TEST_CASES에 보존한다. API Key/Token/Password/Database URL/.env/제품 소스 전체는 업로드 대상이 아니다. 추가 제품 실행 없이 저장 및 검증 후 중단한다.

DOCUMENTATION FIRST. NO DOCUMENTATION, NO COMPLETION.



---

## Follow-up: independent BERT experiment

# 최종 Checkpoint 및 팀 인계 — 2026-12-08

독립 비교 실험 완료. 팀 검토·교차 재현 대기. 제품 통합 완료가 아니다.

## 독립 재계산

`python -B -m experiments.communication_bert.final_checkpoint`

Python 표준 라이브러리만 사용해 저장된 CSV·API 원본 응답에서 confusion matrix,
Accuracy, Macro Precision/Recall/F1, 평균 latency, usage 비용 및 라우팅을 재계산한다.
기존 metrics/compare 함수는 재사용하지 않는다. GPU·모델·API Key·네트워크가 필요 없다.
기존 환경에서 위 명령을 실행했으며 원본 지표와 오차 1e-12 이내 일치.

| 항목 | 독립 확인 |
|---|---|
| BERT Accuracy / Macro-F1 | 0.6000 / 0.5605685336 |
| LLM Accuracy / Macro-F1 | 0.9833333333 / 0.9832915622 |
| Hybrid Accuracy / Macro-F1 | 0.9833333333 / 0.9832915622 |
| BERT / LLM 평균 latency | 5.8582667 / 1338.846965 ms |
| 정상 LLM 응답 | 60건, gpt-6.2-sol |
| usage 비용 | $0.044534, 청구서 확정액 아님 |
| Hybrid 라우팅 | BERT17 / LLM 재사용43 |
| 조건부 호출 감소 가능성 | 17/60 = 28.33%, 시뮬레이션 |

52개 테스트는 승인 전 전체 suite, 후속 15개는 test_accelerated 및
test_accelerated_integrity 재실행이다. 두 범위가 중복되므로 67개 독립 테스트 PASS로
합산하지 않는다. 원본 실행 로그와 `evidence/final-independent-verification.json` 참조.
이번 checkpoint 검증은 학습·LLM 호출·전체 suite를 반복하지 않았다.

## Git에서 재현 가능한 자료

원래 outputs는 제외한다. 소규모 원본 사본을 `docs/bert/evidence/release/results`에 보존했다.
`evidence/release/copy-manifest.json`은 원본/게시 사본 경로, byte 수, SHA256을 연결한다.
가중치·venv·cache·실제 .env는 포함하지 않는다. 모델 SHA/설정/이력은 포함하되 모델 파일은
로컬 `outputs/bert/head-seed42/best`에만 유지한다.

- [최종 Dashboard](evidence/release/results/head-seed42/comparison-handover/index.html)
- [비교 CSV](evidence/release/results/head-seed42/comparison-handover/summary.csv)
- [전체 JSON](evidence/release/results/head-seed42/comparison-handover/dashboard.json)
- [예측·오류 CSV](evidence/release/results/head-seed42/comparison-handover/predictions.csv)
- [BERT 혼동행렬](evidence/release/results/head-seed42/dashboard/confusion_matrix.svg)
- [고정 Dataset Manifest](evidence/release/results/dataset-manifests/head-seed42.json)

GitHub HTML은 원본 코드로 보일 수 있으므로 다운로드 후 브라우저에서 연다.
새 checkout에서도 표준 Python으로 final_checkpoint 명령을 실행해 수치를 재현한다.
기존 전체 tests/test_workflow.py는 pending CSV를 전제로 작성됐으므로 승인된 최종 CSV에
전체 suite를 무조건 재실행하지 않는다. 원래 PASS 범위와 현재 evidence 재계산을 구분한다.

## 담당자별 인계

| 수신 대상 | 인계 및 확인 요청 |
|---|---|
| PROJECT 2 BRAINSTORM #06 | 6-class 한국어·영어 분류 비교 결과. LLM/Hybrid 98.33%, BERT60%. 합성 60건 성능이지 제품 성능 보장이 아님 |
| 강신영 | Dashboard HTML, summary.csv 9행, per-class.csv18행, predictions.csv60행, dashboard.json. latency 실측과 conditional_simulation 분리 표시 |
| 이진욱 | dataset.jsonl210행, train120/validation30/test60, KO/EN105씩, 35 scenario family. 데이터 schema·split·사용자 일괄 승인 기록 확인 |
| 14_MULTI_AGENT_INTEGRATION | 제품 연결 보류. 향후 별도 승인·새 평가 데이터·오류 정책·API 계약 검토 필요. 여덟 번째 Agent가 아님 |
| 17_SYSTEM_QA_TEST_CASES | 기존52·후속15 중복 범위, offline 검증 및 stdlib 재계산 명령. 전체 live business E2E 증거로 사용 금지 |
| 18_PRELIMINARY_PRESENTATION | 목적: 고객 의도6종; 방법: freeze encoder+head와 GPT-6.2 Sol 및 고정 Hybrid; 성과: 비용/정확도/보류 분석; 한계: 합성·소규모·재사용 시뮬레이션 |

## 안전·제한

소켓 권한 실패 1건 후 60건 성공, 실패 예약 포함 $1.095196 < 승인 $1.25.
처음 실패의 청구는 독립 확인되지 않았다. 기존 GPT-6.1 Terra와 비교 모델은 다르다.
Hybrid는 응답 재사용 실험이며 실제 조건부 호출의 비용·latency는 미검증.
공식 BERT 가짜뉴스 탐지 과제 대체 여부는 강사 승인 전 **미확정**.
DB/Supabase·다른 Worktree·기존 Agent 코드는 변경하지 않는다.
팀 인계 자료 준비 및 공식 폴더 저장과 팀원의 실제 수령·검토 완료는 구분한다.

## 공식 저장 규칙

수업용 계정 dominickim77@gmail.com. MASTER PLAN v0.3의 영역별 폴더·이름/버전 규칙을 확인했다.
AI 문서 5개는 05_AI_Agent_Automation, DAY06 일지는 03_Daily_Development_Log에 저장한다.
기존 문서 덮어쓰기·이동·공유권한 변경 없음. Drive ID/부모/내용 검증은 publication 기록에 남긴다.


GitHub: https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/experiment/ai-communication-bert
