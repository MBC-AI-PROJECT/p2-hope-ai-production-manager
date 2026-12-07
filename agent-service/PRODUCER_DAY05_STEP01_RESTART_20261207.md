# Producer DAY05 / STEP01 — 개발 재개 및 두 번째 LIVE 준비 검토
2026-12-07 KST · TEAM HOPE · 김형석 · Codex

상태: 재개 점검 PASS / PREPARED_NOT_EXECUTED / LIVE 및 공동 통합 REVIEW_REQUIRED.
이 보고서는 실행 승인이 아니다. 제품 구현 변경과 유료 실행 없이 STEP01에서 중단한다.

## 기준 및 Git
- Branch: feature/ai-producer-agent.
- Local HEAD와 GitHub 실제 branch 조회 SHA 모두 1910eaba505746a5de6357465ccecb1387feaee8.
- 코드: https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/commit/1910eaba505746a5de6357465ccecb1387feaee8
- 기준 보고서 원문 확인: https://drive.google.com/file/d/1RbFPUT3GTqFMvq03c18lKMdZcSJbgtEQ/view
- 종료 보고서 원문 확인: https://drive.google.com/file/d/1BORzRUAldSQxT-z5Zk50pCZOlA-fbRpo/view
- tracked/staged diff 0. 기존 untracked 91개: 문서10, receipt/manifest12, ZIP4, 실행 검토본1, 분석 helper3, evidence61. 기존 파일 삭제·수정 없음.
- 새 문서와 evidence/day05-step01-20261207만 추가. 기존 전체 저장소 clean이라고 표현하지 않는다.
- git ls-remote는 sandbox 네트워크 실패 및 재조회 대기로 중단. GitHub connector의 실제 branch commit 조회로 대체했다. fetch/push/commit/PR/merge 없음.

## 실제 점검
| 항목 | 결과 |
|---|---|
| 전용 .venv | CPython 3.12.10, include-system-site-packages=false |
| 의존성 | jsonschema 4.25.1 / referencing 0.37.0 / httpx2 2.17.0 |
| pip --isolated check | No broken requirements found, exit 0 |
| V0.4 manifest 소스 | 11/11 SHA256 일치 |
| V0.4 manifest artifact | 30/30 SHA256 일치 |
| STEP17 checkpoint | 41/41 raw SHA256 일치 |
| 최종 report 소스 해시 | 6/6 일치 |
| 기존 untracked | 91개 inventory와 후속 해시 일치 |
| 보호 저장소 | 기존 private_root / verify_private_directory, PRIVATE_STORAGE_PASS |
| 실행 검토본 | 지정 SHA256 일치, PowerShell Parser 오류 0; 실행하지 않음 |
| V0.4 prepare | exit 0, PREPARED_NOT_EXECUTED, 실험 및 사례 승인 false |

sandbox에서 처음 Python base executable 접근이 실패했으나, 검토된 실행 권한으로 동일 .venv를 실행하여 확인했다. 재설치·패키지 변경 없음. 보호 저장소는 경로/ACL만 읽었다. 키 조회·출력, 승인·guard·원장 본문 조회 및 변경 없음. 두 번째 guard 존재 여부와 실제 승인 상태를 별도로 조회했다고 주장하지 않는다.

최종 과거 제품 테스트 증거는 evidence/optimization-20261204/report.json:
신규41 + 준비49 + 안전45 + Runtime41 + Mapper42 + Hardening33 = 251 PASS.
오늘 재실행하지 않았다. final-report.json은 중간 증거다. 분석용7 PASS는 별도.
오늘의 audit.py는 해시·정적 계약 비교이며 제품 테스트가 아니다.

## prepare 및 검토본
agent-service에서 실행:
```powershell
.venv/Scripts/python.exe -B -m pip --isolated check
.venv/Scripts/python.exe -B -c "from producer_live_safety import private_root,verify_private_directory; verify_private_directory(private_root()); print('PRIVATE_STORAGE_PASS')"
.venv/Scripts/python.exe -B producer_live_experiment.py --mode prepare --provider openai --cases 1 3 --batch-seconds 240 --runtime-version 0.4
```
Scope: 285a1da92df6b0a7f8b933c89bbc4902ff1185c6c3158420ea2d61141aa28ed0 — 기준과 정확히 일치.
prepare UUID: 7d3f6770-b311-4983-ad40-3475e1024f2e. 승인 발급용으로 재사용하지 않는다.
실제 승인 파일은 만들지 않았다. 입력·Mock Backend·Prompt 및 코드가 scope에 결합된다.
검토본 STEP17_SECOND_LIVE_REVIEW_ONLY.ps1 SHA256:
ea94bf501cd1d1f6e210ef4b41e45bdaa5f28e66c96a3a53c447c2e38e4b8633.
스크립트는 새 승인 후 운영자가 실행할 때만 새 UUID, 15분 만료, CreateNew 승인/별도 guard를 만든다.
현재 이 스크립트는 실행 금지 상태다. 실패 후 guard 삭제/원장 초기화/자동 재시도 금지.

## 공식 API 및 공동 통합
공식 API Contract 폴더 조회에서 최신 확인 파일은 P2_BE_OpenAPI_20261204_v0.14-candidate.json:
https://drive.google.com/file/d/1kxwhH6qyS6G8qZUvpTXzc--CsNLQe1Zx/view
파일명 v0.14-candidate와 내부 info.version 0.3은 별개다. 공동 승인 증거는 확인되지 않았다.
조회 범위 밖 최신 문서나 승인 존재 여부까지 보장하지 않는다.

Producer PlanMapper는 producer_references/openapi-v0.8-candidate.json을 고정 참조한다.
Python JSON 객체 비교 결과 기존 스키마 전체는 의미상 동일하다. 초기 PowerShell 문자열 비교의 false는 0.0/0 등 숫자 표기 차이였다. schema-comparison.json은 초기 문자열 비교 증거이며 최종 판단은 audit-result.json이다.
기존 경로 중 의미상 변경은 /api/v1/invoices이고 14개 새 경로가 추가됐다.
Producer B12/B13와 계획 저장·검토의 기존 계약에 의미상 변경은 발견되지 않았다.
v0.13→v0.14는 기존 경로 변경 없이 Agent Run 3개 경로 및 관련 스키마 추가:
B35 생성, B36 이벤트, B37 상태 갱신, B38 목록, B39 상세. candidate 상태, 권한 및 Idempotency-Key 적용.
향후 PM/Producer 실행 ID·이벤트·결과 참조 연결은 공동 계약 합의 후 검토한다. 이번 Mock-only 모델 실험은 Backend API를 호출하지 않는다.

실제 GitHub 조회:
- main: 290525d572d3b1d772cf35f416984629aa52fec4 (공동 환경 설정 merge).
- Backend: b4fa5561f9816471defd9bb931d4b9ff0586d211 (환경변수 기반 DB 선택).
- PM: f830739abb072372c2f8d428c4f1888434114115 (offline orchestration, resume/B29 gate).
- Estimator: c0ea9513fcde28296fc6b835f532456aa137b0a9 (offline B14/B15, 계획 검토 gate).
브랜치 커밋과 문서상 구현 현황만 확인했으며 이들 테스트를 재실행하거나 통합하지 않았다.
PR 검색은 빈 응답이므로 PR 부재나 전체 통합 완료의 증거로 쓰지 않는다.
실제 Backend/RAG/DB 연동, 팀 재현, 공동 통합은 NOT_TESTED / REVIEW_REQUIRED.

## 두 번째 LIVE 선행 조건 및 인계
1. 운영자가 현재 Credit, 첫 실험 실제 Billing, 모델 사용 가능 여부/현재 가격, Producer Key 유효기간과 공급자 지출 설정을 확인한다. 키 값은 AI에 전달하지 않는다. 과거 USD4.97은 현재 잔액이 아니다. 이번에는 계정/키를 조회하지 않았다.
2. 위 HEAD·scope·스크립트 해시·ACL 및 한도를 실행 직전 재확인한다. price_date는 기존 2026-12-04이며 가격 수정이 필요하면 코드/scope 변경을 별도 검토한다.
3. 새 V0.4 scope에 대한 명시적 사람 승인 필요. 기존 STEP13 승인·guard·원장 재사용 금지. 새 UUID/15분 만료/별도 STEP17 guard를 운영자 실행 시 발급한다. 중복 guard면 중단하며 삭제하지 않는다.
4. OpenAI gpt-6.1-terra, 합성 L03-01/L03-03, MOCK ONLY. 모델5/사례·10/전체, 도구20/사례, 요청30/사례120/Batch240초, 입력200000/출력8192 tokens, 예약USD1.30/사례·USD3.00/전체, retry0. 로컬 예약은 실제 청구 상한 보장이 아니다.
5. 신규 승인 후 운영자만 검토본을 1회 실행한다. 오류·usage 불명·한도·scope/권한/승인 충돌 시 중단한다.
6. 이후 비민감 stdout/stderr/execution을 검토한다. exit0과 사례 PASS를 구분하고 실제 ProducerOutput의 Schema/업무 규칙/근거/날짜별 단가/SavePlan Preview를 확인한다. REVIEW_REQUIRED 및 can_submit_estimate=false 경계를 유지한다.
7. 결과가 생성된 뒤 11항목 Human Evaluation을 사람이 수행한다. 현재 실제 제작 계획 품질·비용 개선·V0.4 Provider 수락은 NOT_TESTED.

## 문서·제한
새 파일: 본 개발 재개 보고서 및 evidence/day05-step01-20261207의 감사 스크립트·실제 결과·untracked inventory·정적 계약 비교·공식 후보 계약 사본·관측 요약.
계약 사본은 JSON 파싱 후 재직렬화한 읽기 전용 비교 증거이며 원본 raw bytes 보존본이 아니다.
제품 코드/공통 계약/fixture/환경 설정 변경 없음. 유료 LLM 호출0, 승인 파일 생성0, 기존 제품 테스트 반복0.
Google Drive 업로드 및 readback 결과는 별도 receipt로 기록한다. 팀 검토/실제 LIVE/통합이 남아 있으므로 전체 개발 DONE 선언은 하지 않는다.
AI 보조: Codex가 읽기 전용 대조 및 문서화를 수행했다. 스킬: using-superpowers, verification-before-completion, google-drive.
