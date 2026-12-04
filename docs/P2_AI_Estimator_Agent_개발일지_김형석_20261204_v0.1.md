# Estimator STEP 02 — 개인정보 보호 및 재현성 개발일지

2026-12-04 KST / HOPE / 김형석

**FINAL COMMIT READINESS: READY — 개인정보 원본을 제외한 오프라인 재현 패키지 기준.**

## 어제 구현과 오늘 변경의 구분

12월 3일 기능 구현·4개 결함 수정과 48 PASS/CLI 6 PASS는 기존 문서에 보존한다. 오늘은 새 제품 기능 없이 원본 공급 절차, 제품/원본 검증 실행 범위, Git 개인정보 제외와 격리 재현을 보완했다. 직전 NOT_READY 사유였던 필수 원본의 비공개 공급·재현 문제가 해결됐다. 이전 인계/QA 보고서는 당시 기록으로 보존하며 본 문서와 STEP02 CSV/manifest가 최신 기준이다.

## 변경 파일과 결정

- agent-service/verify_estimator.py: product/references/full 명령 분리. 기본값 full 유지. 기존 test_reference_manifest_integrity를 삭제/수정하지 않고 명시적으로 분리 실행. product 결과에는 reference_integrity=NOT_TESTED 기록.
- agent-service/supply_estimator_references.py: 다운로드된 raw 해시·크기를 먼저 검증하고 기존 사본을 재현. 출력 해시도 기존 manifest와 대조. 기존 파일 불일치 시 덮어쓰지 않고 실패, 두 입력 모두 확인 후 새 파일만 생성. HTTP/DB/LLM 호출 없음.
- agent-service/estimator/reference-supply.json: 공식 Drive 출처, 원래 다운로드 이름·크기·raw SHA-256 및 정확한 변환 절차.
- agent-service/tests/test_estimator_supply.py: 원본 누락, 잘못된 raw, 변환/기존 파일 보존, 테스트 범위 분할의 4개 테스트 추가.
- agent-service/estimator/README.md: 세 실행 범위와 공급 가이드 연결.
- agent-service/.gitignore 및 local-estimator-private/.gitignore: 개인정보 사본 두 개와 다운로드/격리 환경을 Git 제외. 기존 원본 파일 자체는 수정하지 않음.
- docs/estimator-reference-reproduction-20261204.md: 팀원 확보·공급·오류 대응 안내.
- STEP02 CSV/manifest 및 실행 증거: 실제 검증과 Commit 목록 기록.

기존 원본 manifest, 공식 Fixture, Producer Schema, OpenAPI 및 기존 48개 테스트 파일은 변경하지 않았다. shared 계약/다른 Worktree 수정 없음. 모든 프로젝트 파일은 07 worktree 내부에 저장했다.

## 원본 확인과 공급

Google Drive 스킬의 metadata/raw fetch를 사용하여 권한 있는 연결로 공식 text/markdown 파일을 다운로드했다. 실제 다운로드 SHA-256은 Drive 메타데이터와 모두 일치했다. master raw 111789 bytes, automation raw 39692 bytes. 원래 manifest의 connector_text_utf8 사본과 raw는 같지 않다. UTF-8 strict decode → CRLF를 LF로 변경 → LF 하나 추가 → UTF-8(no BOM) 변환으로 기존 두 사본 해시가 **정확히 일치**했다. 원래 기대 해시를 변경하지 않았다.

원래 로컬 사본/manifest와 실제 raw를 모두 보존했다. 개인정보 제거 사본을 만든 것이 아니며 파생 사본에도 개인정보가 있으므로 raw와 파생본 모두 Git 제외한다. 실제 이메일 주소는 문서·증거에 재출력하지 않는다. raw 출처/hash는 reference-supply.json, 파생본 출처/hash는 기존 references/manifest.json에 구분되어 있다.

네트워크는 공식 Drive 읽기와 그 반환 파일 다운로드에만 사용했다. 실제 Backend/API/DB/LLM/RAG 호출은 없다. 자동 다운로드나 계정 저장 기능은 구현하지 않았다.

## 실제 검증 결과

격리 위치: `local-estimator-private/case-step02/`. Git clone 명령은 사용하지 않고 **Commit 허용 파일만 복사한 깨끗한 사본**으로 검증했다. 입력 파일 및 해시는 `agent-service/evidence/estimator-step02-20261204/snapshot-inputs.json`에 있다. 제외 목록과 개인정보 파일은 복사하지 않았다. 이후 B에서 공식 raw를 도구로 공급하고 C에서 격리 사본 하나에만 합성 변조를 추가했다. 기존 원본이나 다른 worktree는 건드리지 않았다.

| 사례 | 제품/전체 | 원본 감사 | CLI | 실제 exit |
|---|---|---|---|---|
| A: Commit 파일만 | product 51 PASS, FAIL/ERROR/SKIP 0 | NOT_TESTED | 6 PASS | 0 |
| B: Drive raw 공급 후 | full 52 PASS, FAIL/ERROR/SKIP 0 | 별도 references 1 PASS, 원본 17개 일치 | 6 PASS | 0 |
| C: 원본 2개 누락 | full 51 PASS, 2 subtest ERROR | references FAIL, 2 ERROR | 제품 데모 PASS이나 전체 FAIL | 1 |
| C: 격리 원본 1개 변조 | full 51 PASS, 1 FAIL | references FAIL, 1 FAIL | 제품 데모 PASS이나 전체 FAIL | 1 |

전체 52개 = 기존 48개 + 공급 절차 4개. product 51개에는 제품과 공급 도구 검증이 포함되고 원본 감사 1개는 제외된다. 원본 누락 시 2 ERROR는 한 테스트의 두 subtest 결과이며 테스트를 삭제하거나 skip 처리하지 않았다. C의 FAIL/exit 1은 의도한 차단 결과로, 이를 PASS로 변경하지 않는다.

작업 원본 환경에서도 full 52 PASS / 0 FAIL / 0 ERROR / 0 SKIP, 0.84899초를 확인했다. 실행 증거: `agent-service/evidence/estimator-20261204T094907161130+0900/`. 격리 실행 증거와 정확한 명령/종료 코드는 `agent-service/evidence/estimator-step02-20261204/summary.json` 및 각 사례 폴더에 있다. CLI 실제 출력은 A-cli.json/B-cli.json이다.

## 재현 명령

```powershell
python agent-service/verify_estimator.py --scope product
python agent-service/supply_estimator_references.py --raw-dir local-estimator-private/raw
python agent-service/verify_estimator.py --scope references
python agent-service/verify_estimator.py --scope full
```

별도 CLI: agent-service에서 `python -m estimator.demo --output <새 파일>`.
이번 실행은 기존 Python 3.12 가상환경 `..\p2-hope-ai-production-manager\agent-service\.venv\Scripts\python.exe`를 실행만 재사용했다. 설치나 다른 환경 변경 없음. 팀원은 본인의 Python 환경과 requirements-estimator.txt를 사용한다.

## 개인정보 검사와 인계

최종 CSV INCLUDE 전체를 대상으로 이메일/토큰/개인키 패턴을 검사하고 계정 경로와 작성자 메타데이터를 검토했다. 실제 결과와 전체 Commit 파일별 해시는 STEP02 manifest에 기록한다. 작성자 실명, 공식 Drive 파일 ID와 Git commit ID, 프로젝트 경로, 과거 기록의 <USER_HOME> 경로가 남을 수 있으며 이는 비밀키가 아니다. 개인정보가 전혀 없는 패키지라고 주장하지 않는다. 실명은 책임자·공식 출처 표시에 사용하며 기존 문서 보존 요구 때문에 삭제하지 않았다. API credential은 발견되지 않았지만 패턴 검사의 한계는 남는다.

최종 파일 목록: docs/estimator-step02-commit-files-20261204.csv. 해시/출처/검사 결과: docs/estimator-step02-manifest-20261204.json. 전체 파일의 절대 경로는 CSV에 제공한다. private 폴더와 캐시는 제외이며 그 안의 격리 사본을 중복 Commit하지 않는다. 오늘 생성한 증거·검증 도구·가이드·일지는 포함한다. 이전 문서/CSV는 과거 기록으로 보존한다.

공식 Drive `05_AI_Agent_Automation`에 CT가 인계할 자료: 기존 기술설계·개발·검증·인계 보고서, 12월 3일 개발일지, 오늘 개발일지, 최신 README, 기존 최종 QA 보고서, 원본 공급 가이드, STEP02 CSV/manifest, STEP02 실행 증거, 기존 출처 manifest 및 reference-supply.json. **원문 개인정보 파일과 raw는 업로드 패키지에 추가하지 않고 기존 공식 Drive 링크를 사용한다.** 이번 Drive 업로드는 하지 않았다.

## 한계 및 종료 상태

READY는 검토 가능한 오프라인 Commit 패키지의 준비 판정이다. 실제 Git checkout/새 가상환경 의존성 설치, 다른 팀원 PC/계정 권한, 실제 Backend/DB/LLM/RAG/PM·Frontend 연동은 NOT_TESTED. 공식 Drive 원본이 바뀌면 고정 hash 불일치로 차단하며 승인된 버전 검토가 필요하다. 전체 프로젝트 DONE/팀 승인/실제 배포 가능 상태를 의미하지 않는다.

Branch feature/ai-estimator-agent, Base/HEAD 290525d572d3b1d772cf35f416984629aa52fec4. Staging/commit/push/merge/deploy 없음. Git 목록과 해시 최종 확인 후 별도 사용자 Commit & Push 지시를 기다린다.

## 최종 파일 대조

Commit 포함 113개, untracked 제외 4개, 별도 ignored 124개(개인정보 원본 2개, raw 다운로드, 격리 사본, 캐시 포함). 전체 CSV 241행. 최초 8개 캐시·로그 수와 오늘 격리 검증 후 ignored 수는 범위가 다르다. INCLUDE 전체 검사에서 비합성 이메일/비밀키 패턴 발견 0개 파일. Staged/Tracked 변경 0, 신규 untracked 117개. 제외 원본은 git check-ignore로 실제 제외됨을 확인했다.

