# DAY 04 / STEP 01 — Producer 독립 환경 검증

2026-12-04 · TEAM HOPE · 김형석 · Codex 실행 보조

## 결과

**PASS: 새 Producer 전용 가상환경에서 기존 42개 테스트 재현.**
42 PASS / 0 FAIL / 0 ERROR / 0 SKIP, exit 0.
suite 3.187초, 기존 검증기 전체 4.824510초, 외부 실행 측정 5.126537초.
검증기 시작: 2026-12-04T09:19:19.725137+09:00.
어제 42개와 동일 suite의 새 환경 재현이며 신규 테스트로 합산하지 않는다.
Communication 고정 기준 211 PASS는 DAY 03 기록이며 오늘 재실행하지 않았다.

## 기준 및 작업 경로

- Worktree: `C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\06_PRODUCER_AGENT`
- Branch: `feature/ai-producer-agent`
- HEAD: `b3f12d563e0ae42c1b557f9f3dc489a1574f4a82` (시작/종료 동일)
- 원문 안내: `agent-service/PRODUCER_REPRODUCTION_20261203.md`
- 설치 명세: `agent-service/requirements-producer.txt` (변경 없음)
- DAY 03 공식 일지: https://drive.google.com/file/d/1i6nesQpT0pIdXTOypg5rH6JMTQ9vXixX/view
- 공통 코드 기준: `1b6b6a7a78b708c55d0826d1711cca659c908c93`
- Backend 계약 기준: `1eb00177a11a8fde22b75410d0d1b9bd20926a42`

## 환경과 설치 경위

전용 환경: `agent-service/.venv`; include-system-site-packages=false.
CPython 3.12.10, pip 25.0.1. 시스템 Python의 표준 라이브러리만 공유하는 일반 venv이다.
Communication 가상환경의 site-packages를 복사하거나 연결하지 않았다.
직접 패키지 import 경로는 모두 Producer `.venv/Lib/site-packages`이며
sys.path에 별도 Communication worktree가 없음을 확인했다.

직접 의존성: jsonschema 4.25.1 / referencing 0.37.0 / httpx2 2.17.0.
하위 의존성: anyio 4.16.0, attrs 26.1.0, h11 0.16.0, httpcore2 2.17.0,
idna 3.20, jsonschema-specifications 2025.9.1, rpds-py 2026.9.1,
truststore 0.10.5, typing_extensions 4.16.0.
pip check: exit 0, No broken requirements found.

기존 로컬 pip http-v2 캐시의 wheel bytes를 읽고 METADATA/WHEEL에서 패키지명·버전·tag를
확인하여 `.venv/wheelhouse`에 복원했다. 출처와 SHA-256은 local-artifacts.json에 기록했다.
wheelhouse에는 후보 버전도 포함되지만 실제 설치 선택은 install-report.json에 기록되어 있다.
외부 다운로드 없이 `--isolated --no-index --no-cache-dir --disable-pip-version-check`로 설치했다.
공유 venv 및 다른 worktree, 기존 캐시에는 쓰지 않았다.

초기 sandbox에서는 py launcher가 설치를 찾지 못했고 절대 Python 경로 접근도 실패했다.
동일 설치 실행 권한을 조정한 뒤 Python 3.12.10을 확인했다. 새 Python 설치는 하지 않았다.
첫 오프라인 설치는 httpcore2 미포함으로 exit 1, 두 번째는 truststore 미포함으로 exit 1.
캐시의 해당 wheel을 추가 확보한 세 번째 설치는 exit 0. 실패 로그도 보존했다.
요구 버전을 바꾸거나 하위 의존성 검사를 생략하지 않았다.

## 실제 실행 명령

아래 준비 명령은 Worktree root에서 실행했다. Python 절대 경로는 로컬 관측값이며
공유 제품 코드에 하드코딩하지 않았다. 캐시 복원 스크립트는 이번 증거 전용이다.

```powershell
& 'C:/Users/EZ/AppData/Local/Programs/Python/Python312/python.exe' -B agent-service/evidence/independent-env-20261204/prepare.py
& 'C:/Users/EZ/AppData/Local/Programs/Python/Python312/python.exe' -B -m venv agent-service/.venv
& './agent-service/.venv/Scripts/python.exe' -B -m pip --isolated install --no-index --no-cache-dir --disable-pip-version-check --find-links agent-service/.venv/wheelhouse -r agent-service/requirements-producer.txt --report agent-service/evidence/independent-env-20261204/install-report.json
& './agent-service/.venv/Scripts/python.exe' -B agent-service/evidence/independent-env-20261204/validate.py
```

설치 재시도는 동일 pip 명령을 subprocess로 실행하여 UTF-8 로그를 보존했다.
validate.py는 환경 확인/pip check 후 작업 폴더를 agent-service로 지정하고 다음을 정확히 한 번 실행했다:

```powershell
& ./.venv/Scripts/python.exe -B verify_producer_plan.py
```

검증 subprocess에는 PYTHONPATH와 credential 환경변수를 전달하지 않았다.
PYTHONNOUSERSITE=1, PYTHONDONTWRITEBYTECODE=1, PYTHONUTF8=1로 실행했다.
기존 검증기의 socket.connect 차단 및 MockTransport를 그대로 사용했다.
실제 LLM/Backend/DB 호출은 수행하지 않았다.

## 증거 파일 — agent-service 기준

- `evidence/independent-env-20261204/report.json`: 환경 검증 판정, 명령·시간·exit, 42개 결과, 원본 보존.
- `evidence/independent-env-20261204/environment.json`: Python, 전체 설치 버전, prefix/sys.path/import 경로.
- `evidence/independent-env-20261204/install-report.json`: 실제 설치 wheel URL(file scheme)·해시·의존성.
- 같은 폴더 `before-hashes.json`, `local-artifacts.json`, `pip-check.txt`, `execution.txt`.
- 같은 폴더 `install.txt`, `install-retry.txt`, `install-final.txt`: 실패2회와 성공1회 로그.
- 같은 폴더 `prepare.py`, `validate.py`, `cache-recovery.txt`, `cache-recovery-final.txt`: 작업 재현 및 캐시 확보 증거.
- `evidence/producer-plan-20261204T091919725137+0900/report.json`: 기존 검증기가 생성한 최종 원본 report.
- 같은 실행 폴더 `unittest.txt`, `P00-BASE.json`~`P06-RISK.json`: suite 및 요청/Mock 호출 증거.

## 원본 보존·Git 및 한계

기존 checkpoint 파일47개 + 기존 미추적3개, 총50개 SHA-256 전후 동일.
코드·공통 모듈·원본 Schema/Fixture4개·requirements·DAY03 문서/증거 변경 없음.
기존 verify_producer_plan.py도 고정 원본과 재사용 코드 대조를 PASS했다.
tracked/staged diff 없음. 기존 미추적3개는 그대로 보존했다.
새 변경물은 본 보고서 및 DAY04 증거 디렉터리2개이고 `.venv`는 기존 .gitignore로 제외된다.
git add/commit/push/PR/merge/rebase/reset/stash 실행 없음.

이번 결과로 이 Windows 호스트의 Producer 독립 venv 재현은 NOT_TESTED에서 PASS로 갱신한다.
DAY03 원문과 requirements의 역사적 NOT_TESTED 표시는 수정하지 않고 본 보고서로 보완한다.
직접 버전만 고정한 기존 명세를 사용했으며 다른 OS/다른 컴퓨터, 팀원 재현, 전체 transitive lock
재현은 검증하지 않았다. 패키지 출처는 기존 로컬 캐시이며 upstream 서명 검증을 주장하지 않는다.
선택 date-time/URI format 패키지를 추가하지 않았다. 기존 검사 범위를 확대 해석하지 않는다.
Communication 최신 코드 통합 REVIEW_REQUIRED; 실제 LLM/Backend/DB 연동 NOT_TESTED.
DAY04 자료의 공식 Drive 저장은 이번 작업에서 실행하지 않음(NOT_SAVED). DAY03 Drive 원문 보존.
AI 보조: Codex가 사용자 승인 범위 내 환경 구성·실행·증거 문서화를 수행. 팀 최종 검토 대기.
검증 결과 보고 후 STEP01 종료. 다음 기능 구현은 시작하지 않는다.
