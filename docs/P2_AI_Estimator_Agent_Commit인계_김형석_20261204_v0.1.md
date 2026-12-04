# STEP 03 RESUME — Commit 준비·인계 기록

2026-12-04 KST / HOPE / 김형석

## 이번 변경

사용자가 원본 보존 및 개인정보 경로 치환 후 selective staging/commit/push를 명시적으로 승인했다. 기존 Estimator 제품 코드와 52개 테스트는 변경하지 않았다. 기존 traceback 증거 2개(각 4곳)와 12월 4일 개발일지(1곳)의 사용자 프로필 접두사만 `<USER_HOME>`으로 치환했다. 원본은 ignored `local-estimator-private/step03-originals/`에 바이트 그대로 보존했다. `docs/estimator-step03-sanitization-20261204.json`이 원본/파생본 경로와 SHA-256을 구분한다. 공유본은 원본 로그 자체가 아니다.

추가한 `agent-service/share_estimator_evidence.py`는 비공개 원시 로그를 별도의 공유 디렉터리로 출력하며 원본을 덮어쓰지 않는다. UTF-8 텍스트에서 Windows 사용자 홈 접두사만 치환하고 나머지 바이트·줄바꿈·결과·오류·exit code를 보존한다. 합성 검사 4개를 실행했다. 새 STEP03 증거 35개도 같은 절차를 적용했다(치환 8곳). 실제 계정명이나 주소를 이 문서에 다시 기재하지 않는다.

기존 원본 manifest와 과거 evidence hash는 수정하지 않는다. STEP02 manifest는 당시 원본 상태를 기록하며, 현재 공유 파생본은 별도 STEP03 manifest로 확인한다. 두 종류의 해시를 혼동하지 않는다. 실제 제품/테스트 파일은 보존했다.

## 실제 회귀 검증

Commit 허용 파일만 복사한 새로운 격리 환경에서 실행했다. 원시 결과는 비공개로 보존하고 공유 결과는 `agent-service/evidence/estimator-step03-20261204/`에 있다.

| 범위 | 결과 |
|---|---|
| Product, 원본 없음 | 51 PASS / 0 FAIL / 0 ERROR / 0 SKIP; reference_integrity NOT_TESTED |
| Full, 공식 raw 공급 후 | 52 PASS / 0 FAIL / 0 ERROR / 0 SKIP |
| References, 공식 raw 공급 후 | 1 PASS, manifest 원본 17개 |
| CLI, 공급 전·후 | 각각 6 PASS |
| Full/References, 원본 2개 누락 | FAIL, exit 1; 2 subtest ERROR |
| Full/References, 격리 원본 1개 변조 | FAIL, exit 1; 1 FAIL |

누락/변조 FAIL은 의도된 차단이며 PASS로 바꾸지 않았다. 자세한 명령·종료코드는 summary.json, 원본/공유 해시는 SHARED_EVIDENCE_MANIFEST.json에 있다. 공식 로컬 원본 17개는 별도 확인하며 격리 사본만 변조했다.

## CHANGES와 Git 범위

CONTRIBUTING.md/AGENTS.md 및 PR template의 CHANGES 요구를 확인했다. 기존 CHANGELOG 파일이 없어 `agent-service/estimator/CHANGES.md`에 컴포넌트 변경 이력을 추가했다. 다른 팀원 공유 코드/다른 Worktree는 수정하지 않았다.

대상 branch: feature/ai-estimator-agent. 사전 HEAD: 290525d572d3b1d772cf35f416984629aa52fec4. 공식 origin: https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager.git.

최종 허용 목록은 docs/estimator-step03-commit-files-20261204.csv, 현재 파일 해시는 docs/estimator-step03-manifest-20261204.json이다. 이전 중단 기록은 해결 경위를 보존하는 기술 문서로 포함한다. 제외 원본·raw·캐시·임시 파일은 포함하지 않는다. Git add는 이 허용 목록의 경로를 명시해서만 실행하며 전체 디렉터리 staging은 하지 않는다.

이 문서는 Commit 직전 기록이다. 실제 Commit SHA/Push/원격 clone 결과는 Commit 이후 로컬 인계 증거로 기록하며, 아직 수행되지 않은 결과를 여기서 성공이라고 주장하지 않는다. main merge/force push/rebase/deploy 및 실제 Backend/DB/LLM/RAG 작업은 금지한다.

## 인계 및 잔여 위험

CT의 공식 Drive 저장 대상: 기존 기술설계·개발·검증·인계 보고서, 두 개발일지(12월 4일은 공유 파생본), 기존 QA 보고서, 최신 README/CHANGES, 원본 공급 가이드, 이 문서, STEP03 허용 CSV/manifest/치환 provenance, STEP03 공유 실행 증거, Commit/Push 후 인계 증거. 개인정보 원문/원시 traceback은 업로드 패키지에서 제외한다. 공식 원본은 기존 Drive 링크로 연결한다. 이번 Drive 업로드는 하지 않는다.

책임자·공식 문서 작성자 실명과 공식 자료 식별자, 교육 프로젝트 경로는 추적성에 필요한 메타데이터로 남는다. 불필요한 개인 계정 경로와 실제 credential은 공유 대상에서 차단한다. 패턴 검사는 모든 비밀정보 부재를 보증하지 않는다.

실제 Backend·DB·LLM·RAG 및 다른 Agent/Frontend 통합, 팀원 PC·권한 재현은 NOT_TESTED. 원격 clone 검증은 Push 성공 이후 시도하며 실행하지 못하면 NOT_TESTED로 기록한다.

## Git 바이트 보존 설정

현재 core.autocrlf=true를 확인했다. 원본 및 manifest 대상 파일이 checkout 시 줄바꿈 변환으로 달라지지 않도록 각 Estimator 경로에 한정된 .gitattributes의 -text 규칙을 추가했다. 다른 Agent 경로에는 적용하지 않는다. 이는 해시 기대값 변경이 아니라 실제 바이트 보존 설정이다. Staged blob과 작업 파일을 직접 대조한다.

Git whitespace 정책은 CRLF를 정상 줄바꿈으로 인정한다. 원본 참고 사본 2개·역사 문서 2개의 EOF 빈 줄과 unittest 저장 로그의 진행 표시 끝 공백은 원본 보존을 위해 해당 artifact 경로에서만 허용한다. 제품 코드의 공백 검사는 유지하며 원본/파생 해시 검증을 생략하지 않는다.
