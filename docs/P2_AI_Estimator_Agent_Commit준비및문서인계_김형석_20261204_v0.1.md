# Estimator V0.1 최종 Commit 준비 및 문서 인계

2026-12-04 KST / FINAL COMMIT READINESS: **NOT_READY**

## 판단과 범위

12월 3일 READY는 로컬 원본을 모두 포함한 오프라인 구현 기준이었다. 이번 개인정보 검토에서는 아래 두 원본을 Commit 제외로 지정했다. 기존 무결성 테스트는 이 파일들을 필수로 읽으므로 해당 목록만으로 새 checkout의 48개 테스트를 재현할 수 없다. 로컬 테스트 PASS와 공유 패키지 준비 상태를 구분한다. 원본, manifest, 테스트, 소스코드, 실행 의존성은 변경하지 않았다. Staging/commit/push/merge/deploy 및 실제 Backend/DB/LLM/RAG 작업은 전혀 수행하지 않았다.

## 개인정보 및 대안

공통 절대 경로: `C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\07_ESTIMATOR_AGENT`

| 원본 상대 경로 | 정보 유형 | 실행 의존성 |
|---|---|---|
| agent-service/estimator/references/master-plan.md | 공식 문서 작성자 메타데이터의 Gmail 주소 1건 | 제품 실행에서는 불필요, 원본 무결성 테스트에서는 필수 |
| agent-service/estimator/references/automation-plan.md | 공식 문서 작성자 메타데이터의 Gmail 주소 1건 | 제품 실행에서는 불필요, 원본 무결성 테스트에서는 필수 |

실제 주소는 재기재하지 않는다. 원본은 connector_text_utf8로 확보한 문서 사본이며 Drive 원본 바이너리라는 뜻은 아니다. 원래 출처 및 hash는 references/manifest.json에 보존되어 있다.

| 방법 | 장점 | 제약 및 이번 결정 |
|---|---|---|
| Git 제외·로컬 원본 보존 | 원본 불변, 주소 공유 방지 | 이번 선택. 새 checkout에서는 원본을 별도 제공받기 전 전체 테스트 불가 |
| 개인정보 제거 공유용 파생본 | 문서 내용을 공유 가능 | 원본 SHA-256과 일치하지 않으므로 원본 대신 사용할 수 없음. 이번에는 생성하지 않음 |
| 계약·Schema만 분리 | 실행 의존성 최소화 | 이미 별도 계약/Schema가 존재. 문서 원본 무결성 감사 의존성은 남음. 테스트를 skip하거나 manifest 항목을 삭제하지 않음 |

추후에는 통제된 원본 공급 절차 또는 공유 패키지 검증과 원본 감사의 명시적 분리를 검토해야 한다. 이는 이번 추가 개발 중단 범위 밖이므로 임의 구현하지 않았다. 개인정보를 제거한 파생 파일은 없으며 원본을 수정·삭제·이동하지 않았다.

신규 파일 전체 텍스트 검사에서 비합성 이메일 패턴은 위 두 파일에서만 각각 1건, 검사한 API 토큰/개인키 패턴은 0건이었다. 작성자 이름과 로컬 계정 경로는 문서에 남아 있으므로 개인정보가 전혀 없다는 판정은 아니다. 패턴 검사는 모든 비밀정보의 부재를 보증하지 않는다.

## 최종 목록

[최종 CSV](estimator-final-commit-files-20261204.csv)가 이번 인계의 기준이다. 12월 3일 CSV는 당시 판단을 보존하는 역사 자료다. 기존 65개 중 포함 61개에서 위 두 파일을 제외하여 포함 59개·제외 6개가 되었다. 이번 새 실행 증거 4개와 인계 문서/CSV/manifest 3개를 더해 **untracked 72개 = 포함 66개 + 제외 6개**다. 별도 ignored 캐시·로그 8개는 모두 제외한다. CSV는 전체 80개 파일의 절대 경로·분류·판정을 제공한다.

제외 6개: 위 개인정보 원본 2개, docs/estimator-precommit-baseline-20261203.json, agent-service/evidence/estimator-20261203T173953470060+0900/의 report.json·unittest.txt·demo.json. 모두 로컬 보존한다. 과거 문서에서 인용하는 초기/수정 전/최종 증거는 추적성을 위해 포함한다. 공식 B14/B15 Fixture, 합성 Fixture 5개, 계약 및 Schema, 출처 manifest는 포함한다. 중복 자료를 임의 삭제하지 않았다.

## 실행 검증

2026-12-04 09:16:32 KST: 48 PASS / 0 FAIL / 0 ERROR / 0 SKIP, 1.120514초. 별도 CLI 6 PASS, exit 0. EST-T15 관련 데모 B14/B15/B29/APPROVAL 0회, STALE_VERSION B15 1회·재시도 0회. 공식 원본 manifest 17개 및 실행 입력 SHA-256 38개가 현재 파일과 일치했다.

루트에서 실행:
```powershell
$env:PYTHONIOENCODING='utf-8'
& '..\p2-hope-ai-production-manager\agent-service\.venv\Scripts\python.exe' agent-service/verify_estimator.py
```
agent-service에서 실행:
```powershell
& '..\..\p2-hope-ai-production-manager\agent-service\.venv\Scripts\python.exe' -m estimator.demo --output 'evidence/estimator-20261204T091632442397+0900/cli-demo.json'
```

이는 원본이 있는 로컬 환경의 결과다. 제외 파일 없는 clean checkout 테스트는 실행하지 않았으며 manifest 테스트의 필수 파일 누락으로 실패하는 의존성을 코드에서 확인했다. 실제 연동과 팀원 재현은 NOT_TESTED다.

## CT 인계

공식 저장 위치: [05_AI_Agent_Automation](https://drive.google.com/drive/folders/176WTRJdEiRRdF3wf_7lM4pe7cdUI0Yrq). 업로드는 CT가 별도로 수행하며 이번에는 업로드하지 않았다.

정확한 절대 경로와 SHA-256은 [인계 manifest](estimator-handover-manifest-20261204.json)의 handover_files에 기록했다.

1. docs/P2_AI_Estimator_Agent_기술설계및개발_김형석_20261203_v0.1.md
2. docs/P2_AI_Estimator_Agent_개발일지_김형석_20261203_v0.1.md
3. agent-service/estimator/README.md
4. docs/P2_AI_Estimator_Agent_최종오프라인QA_김형석_20261203_v0.1.md
5. docs/estimator-final-commit-files-20261204.csv
6. agent-service/evidence/estimator-20261204T091632442397+0900/ 内 report.json、unittest.txt、demo.json、cli-demo.json
7. agent-service/estimator/references/manifest.json 및 docs/estimator-handover-manifest-20261204.json
8. 이 인계 보고서

개인정보 원본 두 파일은 Git 및 이번 CT 업로드 패키지에 넣지 않는다. 이미 공식 Drive에 있는 원문 링크로 출처를 연결한다. 인계 manifest는 개인정보 원본의 출처/해시를 기록하되 원문 주소 문자열을 복제하지 않는다. manifest 자신의 해시는 자기참조를 피하기 위해 내부에 기록하지 않는다.

## 개발일지 보충 및 Git 상태

12월 4일 수행: 실제 개인정보 유형과 의존성 확인 → 세 가지 처리 방법 비교 → 원본 불변 유지 → 48개 및 CLI 6개 재실행 → 전체 파일 목록·출처·해시 인계 작성. 제품 변경 없음. 기존 개발일지는 12월 3일 기록으로 보존하며 이 절을 후속 일지로 함께 인계한다.

Branch feature/ai-estimator-agent, Base/HEAD 290525d572d3b1d772cf35f416984629aa52fec4. tracked/staged diff 없음. 신규 파일만 untracked이며 전체 목록은 CSV에 있다. 다른 Worktree 수정 없음. 최종 준비 장애는 개인정보 제외 원본과 필수 무결성 테스트의 의존성이다. 이를 해소하기 전에는 **NOT_READY**이며, 테스트 우회나 비공개 원본의 무단 포함으로 READY를 만들지 않는다.
