# Backend 검증 도구

저장소 루트에서 실행한다. 개인 PC의 절대 경로나 저장소 폴더명에 의존하지 않는다. Python 3.12를 사용하며 Backend와 Agent 가상환경은 각각 유지한다. 비밀번호·토큰은 터미널의 비공개 입력에만 입력하고 명령행, `.env`, Git, 로그에 기록하지 않는다. 결과는 기본 `backend-validation/results/`에 생성되며 Git에서 제외된다. `--output-dir`로 별도 경로를 지정할 수 있다.

## 1. DEV 마이그레이션·Seed 적용: DB 변경 작업

`verify_local_dev.py`는 **읽기 전용 점검 도구가 아니다.** 기존 `p2_production_manager`에 Alembic `upgrade head`와 공식 합성 Seed를 적용한 뒤 테이블·55행 기준 및 HTTP Health/B03/B06을 확인한다. DB/역할 생성, 삭제, 암호 재설정은 하지 않는다. 마지막 검증이 실패해도 앞서 성공한 마이그레이션·Seed가 자동으로 되돌아가지는 않는다.

반드시 DB 소유자와 내용·백업을 확인하고 적용 승인을 받은 뒤 실행한다. 공유/운영 DB에 사용하지 않는다. 기존 합성 DB를 조회하기만 하려면 이 도구를 실행하지 않는다. `--apply`가 없으면 DB 접속 전에 중단한다. `prepare_dev --apply`를 실행하는 도구는 아니며 정책 chunk/principal 등록도 범위 밖이다.

Backend 기준은 `9d59533b344778234f917ec58987f4b2e9a74ad9`이다. 별도 worktree를 마련하고 해당 checkout의 `requirements.txt`로 독립 `.venv`를 준비한다. 아래 `$backendRoot`를 본인의 경로로 설정한다. 현재 Agent 브랜치에는 Backend 구현이 없으므로 `--backend-root`로 해당 checkout을 명시한다.

```powershell
$backendRoot = (Resolve-Path '..\p2-backend-local-9d59533').Path
git -C $backendRoot rev-parse HEAD
& "$backendRoot\.venv\Scripts\python.exe" -B .\backend-validation\verify_local_dev.py --help
# DB 변경 승인 후에만 실행:
& "$backendRoot\.venv\Scripts\python.exe" -B .\backend-validation\verify_local_dev.py --backend-root $backendRoot --apply
```

입력할 암호는 관리자 `postgres`가 아니라 해당 로컬 `p2_backend` 계정의 암호다. 쓰기 역할 토큰이 없는 전용 터미널을 사용한다. 검증 HTTP 서버는 127.0.0.1의 임시 포트에서 생성하고 종료하므로 8000번 상시 서버를 대체하지 않는다. 이 도구는 B04 검사가 아니다.

## 2. Agent B04·B06 조회: 읽기 전용 HTTP

`verify_agent_read.py`는 이미 실행 중인 `http://127.0.0.1:8000`에 Agent `BackendAdapter`와 `HttpToolRegistry`를 통해 GET 두 건을 보낸다. `allow_writes=False`이며 DB 직접 접속, 마이그레이션, Seed, 모델 호출, 이메일 발송을 하지 않는다. 서버 시작·종료도 하지 않는다.

```powershell
# Agent 가상환경이 없다면 저장소 루트에서 준비:
py -3.12 -m venv agent-service/.venv
.\agent-service\.venv\Scripts\python.exe -m pip install -r agent-service/requirements.txt
.\agent-service\.venv\Scripts\python.exe -B .\backend-validation\verify_agent_read.py --help
.\agent-service\.venv\Scripts\python.exe -B .\backend-validation\verify_agent_read.py
```

`Temporary read token:`에 8000번 Backend 서버에 설정한 임시 조회 토큰을 비공개 입력한다. 다른 팀원의 토큰을 공유하지 않는다. Backend는 demo 모드, 개인 합성 DEV DB로 별도 실행되어 있어야 한다. [Backend 실행·인증 가이드 v0.1](https://docs.google.com/document/d/1sCl0DB9ojw3Sps-2B6W_9fIHT0DyGxU-/edit)의 서버 실행 절차를 따른다.

확인 대상은 `PRJ-001`(expected revision 1)과 `EML-001` 한 건, 다음 페이지 없음이다. 다른 합성 데이터를 쓰는 경우 이 검사의 PASS 기준과 맞지 않을 수 있다. 실패를 해결하려고 자동으로 Seed를 적용하지 않는다.

## 기존 실행 근거와 이번 변경 검증

2026-12-03 **16:03:27 KST** 김형석 PC 실서버 검증 일지 v0.2와 [원본 JSON](evidence/agent-read-20261203T070327658899Z.json)을 대조했다.

| 항목 | 기존 실서버 결과 | 근거 |
|---|---|---|
| B04 get_project | PASS, HTTP 200 | PRJ-001, revision 1; req_1f768e31dec04a66b65b5a9b8cf5a7e5 |
| B06 get_project_emails | PASS, HTTP 200 | EML-001 한 건, next_cursor 없음; req_03241187504b49b09069b4320e486743 |

원본 일지는 프로젝트 상위 `backend-validation/P2_AI_개발일지_CommunicationAgent실서버조회_김형석_20261203_v0.2.md`이다. JSON은 원본을 그대로 복사한 과거 증거이며 이번 수정본을 실행해서 생성한 결과가 아니다.

이번 작업의 검사 결과: 두 파일 AST 구문 PASS, 각각 `--help` 종료 코드 0 PASS, `--apply` 누락 시 종료 코드 2로 DB 접속 전 차단 PASS, 기존 증거 JSON 바이트 일치와 B04/B06 HTTP 200 기록 대조 PASS. 커밋 대상 5개 파일의 `git diff --cached --check` 통과, 개인 절대 경로·비밀 값 패턴 검출 없음.

**수정본 DB 적용 및 실서버 B04/B06 재실행은 NOT_TESTED**(사용자 요청으로 DB/서버 호출 미실행). 기존 PASS를 새 실행 성공으로 해석하지 않는다. 요구사항 추출·답변 초안·쓰기·승인·모델 통합도 이 PASS 범위에 포함되지 않는다.
