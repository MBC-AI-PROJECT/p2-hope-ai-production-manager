# STEP 06 Experiment Support — 개발일지 및 검증 보고서

Date: 2026-12-07. Status: REVIEW_REQUIRED. Existing product status: INDEPENDENT_COMPLETE (unchanged).

## 목적 및 범위

기존 Estimator의 비교 실험 활용 가능성을 읽기 전용으로 확인했다. 신규 기능 개발, 환경 복구, 실제 Backend/DB/LLM 호출은 수행하지 않았다. 이후 사람의 명시적 승인으로 이 보고서와 CHANGES.md만 Git에 기록한다.

기준 Branch: feature/ai-estimator-agent.
기준 Commit: c0ea9513fcde28296fc6b835f532456aa137b0a9.
소스 기준: https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/tree/c0ea9513fcde28296fc6b835f532456aa137b0a9/agent-service/estimator

## 자료 확인과 AI 협업

공식 참가자 카드 입력은 연결된 Drive 읽기로 대조했다. 공동 인계 메모와 공식 README의 확인은 CT가 완료했다고 사용자가 전달했으며, 이 세션의 직접 검증으로 표시하지 않는다. 로컬 README, Schema, 단가표, Fixture, Mock 매칭 및 Workflow 소스는 직접 검토했다.

AI는 검토 및 문서 초안을 작성했고, 사람은 환경 탐색 범위와 중단 조건 및 문서 Commit/Push를 승인했다. Estimator의 모델 실행은 없었다. 공식 EXP-EST-01~05 항목별 번호 정의는 확보하지 못했으므로 임의 번호를 부여하지 않는다.

## 공유 가능한 검증 증거 요약

이 표는 이번 대화의 실제 도구 출력에서 작성한 요약이며 원시 실행 로그 또는 새 테스트 실행 결과가 아니다.

| 검증 | 결과 | 근거 |
| --- | --- | --- |
| Branch / HEAD | PASS | 지정 Branch와 기준 Commit 일치, Git 조회 Exit Code 0 |
| Reference SHA-256 | PASS | references/manifest.json의 17개 원본 모두 일치 |
| Estimator SHA-256 | PASS | docs/estimator-step03-manifest-20261204.json의 Estimator 항목 34개 모두 일치 |
| CARD A | UNSUPPORTED | 단가 항목은 있지만 대응 저장 Mock 응답 없음 |
| CARD B | UNSUPPORTED | 독립 수수료 계산 기능 없음 |
| CARD C | Static Fixture Match PASS | INITIAL_ESTIMATE 대응 Fixture 정적 일치 |
| CARD C Runtime | NOT_TESTED | 정상 Interpreter 확보 실패 |
| 실제 Backend / DB / LLM 통합 | NOT_TESTED | 호출하지 않음 |

해시 비교는 PowerShell Get-FileHash -Algorithm SHA256으로 수행했고 비교 블록 Exit Code는 0이었다. 두 해시 집합은 일부 중복된다. CHANGES.md의 이번 문서 추가 전 기준 파일 상태에 대한 기록이다. 기존 manifest를 갱신하거나 해시 기준을 변경하지 않는다.

## 환경 문제 및 처리

초기 기존 venv 실행은 Exit Code 103으로 실패했다. Workspace 탐색 중 다른 Agent의 임시 폴더 접근 거부가 발생하여 재귀 탐색을 중단했다. 이후 명시적 승인에 따라 이미 발견한 후보만 개별 확인했다.

| 기존 후보 | 최종 개별 실행 Exit Code | 관측 결과 |
| --- | --- | --- |
| Python Launcher, Python 3.12 지정 | 112 | No installed Python found |
| Producer venv | 103 | 기반 Python을 찾지 못함 |
| Negotiator venv | 103 | 기반 Python을 찾지 못함 |
| Backend local venv | 103 | 기반 Python을 찾지 못함 |
| Backend test venv | 103 | 기반 Python을 찾지 못함 |
| 본 저장소 agent-service venv | 103 | 기반 Python을 찾지 못함 |

개별 확인은 -B 옵션과 sys.version_info, importlib.metadata.version('jsonschema') 조회를 사용했다. Python 본문 실행 전에 실패하여 Python 3.12 및 jsonschema 4.25.1의 정상 작동을 확인하지 못했다. 마지막 개별 조회에서 접근 거부는 발생하지 않았다. 근본 원인은 NOT_DETERMINED이며 제품 결함으로 판정하지 않는다. 설치, 권한 변경, venv 생성/수정 및 패키지 설치는 하지 않았다.

## Runtime 및 인계 제한

CARD C Runtime을 실행하지 않아 실제 Request/Response, 금액, Evidence IDs, can_submit_estimate, Runtime 시간은 미수집이다. B13/B14/B15는 호출하지 않았다. 저장 응답을 실제 Backend 계산 또는 LLM 성공으로 집계하지 않는다. 참가자 입력 수치, 정답, 비공개 실험 결과, 개인 경로 및 원시 실행 로그는 이 공유 보고서에 포함하지 않는다.

기존 52 PASS, 원격 Product 51 PASS, CLI 6 PASS는 과거 기록이며 이번 재실행 결과가 아니다. 기존 V0.7 계약과 최신 후보 계약의 통합 호환성도 검증하지 않았다.

추가 환경 복구 없이 실험 지원을 종료했다. 향후 재실행은 정상 기존 Interpreter의 버전 및 의존성 확인 후 기존 README와 initial Fixture 절차를 따르며, 별도 작업으로 취급한다. Runtime NOT_TESTED와 기존 INDEPENDENT_COMPLETE를 유지한다.

## 변경 및 문서화

이번 Commit 대상은 agent-service/estimator/CHANGES.md와 본 보고서뿐이다. 기존 미추적 evidence 폴더 및 precommit baseline 파일은 STEP 06 대상이 아니므로 제외한다. 제품 코드, Fixture, Reference, 환경 및 DB 변경은 없다. 공식 Drive 저장과 참가자 공유는 수행하지 않았으며 별도 승인 대상이다. STEP 06 전체 DONE 또는 팀 검토 완료를 주장하지 않는다.
