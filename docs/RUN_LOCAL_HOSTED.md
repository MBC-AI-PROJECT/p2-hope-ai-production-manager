

# 로컬 통합 실행 가이드 — Frontend 5176 · Backend 8003 · Agent 8012 (Supabase)

한 PC에서 프론트엔드·백엔드·Agent 세 서버를 모두 띄우고, DB만 팀 공동 Supabase를 쓰는 방법이다.
**코드는 수정하지 않는다.** 설정 파일 2개(`.env.office`, `.env.agent`)와 인증서 2종만 준비하면 된다.

> 2026-12-10 실제 PC에서 세 서버 기동까지 확인한 순서로 작성했다.

---

## 0. 전체 구조

```mermaid
flowchart LR
    B[브라우저] -->|https| F[Frontend 5176<br/>Vite Office HTTPS]
    F -->|/api/v1/office/* 프록시| BE[Backend 8003<br/>office_hosted]
    BE -->|SSL + CA 인증서| DB[(Supabase<br/>p2_office_runtime)]
    BE <-->|서명된 HTTP 토큰| AG[Agent 8012<br/>serve_office_http]
```

| 서버 | 주소 | 설정 파일 | 터미널 |
|---|---|---|---|
| Backend | http://127.0.0.1:8003 | `.env.office` | 터미널 ① (루트) |
| Frontend | https://127.0.0.1:5176 | `.env.office` (같은 파일) | 터미널 ② (`frontend`) |
| Agent | http://127.0.0.1:8012 | `.env.agent` | 터미널 ③ (`agent-service`) |

> 기존 업무 API(`backend.main:app`, 8000)는 기존 `.env`를 그대로 쓴다. 8003은 `.env.office`를 써서 **DB 계정이 섞이지 않게** 분리한다.

---

## 1. 준비물 체크리스트

| ✔ | 준비물 | 어디서 |
|---|---|---|
| ☐ | Python 3.12 + 저장소 `.venv` | §2 |
| ☐ | Node.js **20.6 이상** (`node -v`) | §2 |
| ☐ | Supabase `p2_office_runtime` 계정과 비밀번호 | 팀 담당자 / §3 |
| ☐ | Supabase CA 인증서 `prod-ca-2021.crt` | §4 |
| ☐ | 로컬 HTTPS 인증서 `127.0.0.1.pem`, `127.0.0.1-key.pem` | §5 |
| ☐ | Office 로그인 계정 (예: STEP37-QA-ADMIN) | 팀 담당자 |

인증서는 모두 `C:\workspace\certs\` 폴더에 모은다(저장소 밖).

```powershell
New-Item -ItemType Directory -Force C:\workspace\certs
```

---

## 2. 패키지 설치 (처음 한 번)

저장소 루트에서 실행한다.

```powershell
cd C:\workspace\p2-hope-ai-production-manager

# Python 가상환경 (이미 있으면 건너뜀)
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1

# Backend 패키지
python -m pip install -r requirements.txt

# Agent 패키지 (httpx2 등) — 빠뜨리면 "No module named 'httpx2'"
python -m pip install -r .\agent-service\pm_commands\requirements-step03-lock.txt

# Frontend 패키지
npm --prefix .\frontend ci
```

`Activate.ps1`이 막히면 같은 터미널에서 먼저 실행:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

---

## 3. Supabase 상태 확인 (Supabase 대시보드 → SQL Editor)

```sql
select rolname from pg_roles where rolname = 'p2_office_runtime';
select version_num from public.alembic_version;
select has_column_privilege(rolname, 'public.project', 'requirements_json', 'SELECT') as requirements_select,
       has_column_privilege(rolname, 'public.project', 'requirements_json', 'INSERT') as requirements_insert
from pg_roles where rolname = 'p2_office_runtime';
```

| 결과 | 판단 |
|---|---|
| `p2_office_runtime` 존재, `0008_office_requirements_read`, 두 열 권한 모두 `true` | 다음 단계로 진행 |
| `0007_office_service` | 0008 적용 승인과 점검 시간 확보가 필요하다. 열 권한을 수동으로 부여한 DB도 0008 revision을 기록해야 한다. |
| 역할 없음, 다른 revision 또는 권한 누락 | [Hosted Office 권한 가이드](step37-office-supabase.md)를 확인하고 팀 담당자와 조치한다. |

점검 및 적용은 저장소 루트에서 수행한다. `check`는 읽기 전용이며 유지보수용 PostgreSQL URI는 숨김으로 입력한다. `.env.office`는 TLS CA 설정에 사용한다. 0008 적용 전에 백업 또는 복구 지점을 확인하고, `check`에 나온 고객·프로젝트·Principal 건수를 승인받는다. 아래 건수는 예시다.

```powershell
.\.venv\Scripts\python.exe -m dotenv -f .env.office run -- .\.venv\Scripts\python.exe -B -m scripts.migrate_office_service --action check

# 아래 세 숫자를 적용 직전 승인한 고객·프로젝트·Principal 건수로 바꾼다.
$approvedCounts = @(10, 22, 4)
.\.venv\Scripts\python.exe -m dotenv -f .env.office run -- .\.venv\Scripts\python.exe -B -m scripts.migrate_office_service --action upgrade --confirm 'upgrade:rpttezfaefshyjqcnnnu:0008_office_requirements_read' --expected-counts @approvedCounts
```

적용 명령은 revision과 승인 건수를 확인한 뒤 마이그레이션과 적용 후 건수 비교를 한 트랜잭션에서 수행한다. 불일치 시 중단한다. 적용 후 `check` 및 위 SQL로 revision·권한을 다시 확인한다. `downgrade`도 승인 건수와 대상 revision에 맞는 확인 문자열이 필요하며, 0008의 열 조회 권한을 회수하므로 별도 승인 후 실행한다.

---

## 4. Supabase CA 인증서 받기

1. Supabase 대시보드 → **Project Settings → Database**
2. **SSL Configuration → Download certificate**
3. 받은 파일을 `C:\workspace\certs\prod-ca-2021.crt`로 저장

---

## 5. 로컬 HTTPS 인증서 만들기 (mkcert)

```powershell
winget install FiloSottile.mkcert
```

> ⚠️ 설치 후 **VS Code를 완전히 종료했다가 다시 켠다.** 새 터미널 탭만 열면 `mkcert` 명령을 찾지 못한다.

```powershell
cd C:\workspace\certs
mkcert -install        # "인증서를 설치할까요?" → 예
mkcert 127.0.0.1
```

`C:\workspace\certs`에 다음 두 파일이 생기면 성공:

- `127.0.0.1.pem` (인증서)
- `127.0.0.1-key.pem` (키)

---

## 6. 설정 파일 복사본 만들기

템플릿은 `docs/env-templates/`에 있다. **복사본에만** 실제 값을 넣는다. 복사본(`.env.office`, `.env.agent`)은 `.gitignore`의 `.env.*` 규칙으로 Git에 올라가지 않는다.

```powershell
cd C:\workspace\p2-hope-ai-production-manager
Copy-Item docs\env-templates\office.env.template .env.office
Copy-Item docs\env-templates\agent.env.template  .env.agent
```

> 두 파일은 모두 **저장소 루트**(`.env`와 같은 위치)에 있어야 한다. `frontend`나 `agent-service` 폴더 안에 만들지 않는다.

---

## 7. 토큰 생성과 배치

```powershell
python -c "import secrets;[print(n+'='+secrets.token_urlsafe(48)) for n in ['P2_PM_SERVICE_TOKEN','P2_PM_ACTOR_HMAC_KEY','P2_OFFICE_READER_SERVICE_TOKEN','P2_OFFICE_READER_HMAC_KEY']]"
```

출력된 4줄을 아래 표대로 붙여넣는다. **같은 출력에서 복사**해야 두 파일 값이 일치한다.

| 출력된 줄 | `.env.office` | `.env.agent` |
|---|:---:|:---:|
| `P2_PM_SERVICE_TOKEN=...` | ✅ | ✅ |
| `P2_PM_ACTOR_HMAC_KEY=...` | ✅ | ✅ |
| `P2_OFFICE_READER_SERVICE_TOKEN=...` | ✅ | ✅ |
| `P2_OFFICE_READER_HMAC_KEY=...` | ✅ | ❌ **넣지 않음** |

> 토큰은 화면 캡처·채팅·커밋에 남기지 않는다. 노출됐다면 다시 생성해 두 파일을 함께 교체한다.

---

## 8. `.env.office` 나머지 값 채우기

| 항목 | 넣을 값 | 주의 |
|---|---|---|
| `DATABASE_URL` | `<RUNTIME_PASSWORD>` 자리에 runtime 비밀번호 | 사용자명은 반드시 `p2_office_runtime.rpttezfaefshyjqcnnnu` (`postgres.` 관리자 계정은 거부) |
| `P2_OFFICE_SUPABASE_CA` | `C:\workspace\certs\prod-ca-2021.crt` | 파일이 실제로 있어야 함 |
| `P2_OFFICE_PUBLIC_ORIGIN` | `https://127.0.0.1:5176` | 이 값 외에는 로컬에서 거부됨 |
| `P2_OFFICE_TLS_CERT_FILE` / `KEY_FILE` | §5에서 만든 두 파일 경로 | |

비밀번호에 `@ : / #` 같은 특수문자가 있으면 URL 인코딩한다(예: `@` → `%40`).

수정 후 **Ctrl+S로 저장**한다. 저장하지 않으면 Frontend가 5173 일반 모드로 뜬다.

---

## 9. 실행 (순서 중요: ① → ② → ③)

모든 터미널은 `(.venv)`가 켜진 상태에서 시작한다.

VS Code 터미널 오른쪽 위의 **분할(⫴) 버튼**을 두 번 눌러 한 화면에 터미널 3칸을 만들고, 왼쪽부터 ①·②·③ 명령을 하나씩 입력한다. 세 칸 모두 저장소 루트에서 시작한다.

![터미널 3칸에 ① Backend 8003, ② Frontend 5176, ③ Agent 8012 실행 명령을 입력한 화면](images/run-local-3-terminals.png)

*왼쪽 ① Backend 8003 · 가운데 ② Frontend 5176 · 오른쪽 ③ Agent 8012. 앞 서버가 뜬 것을 확인한 뒤 다음 칸에서 Enter를 누른다.*

### ① Backend 8003 — 터미널 ①

```powershell
cd C:\workspace\p2-hope-ai-production-manager
python -B -m uvicorn backend.api.office_hosted:create_app --factory --host 127.0.0.1 --port 8003 --workers 1 --env-file .env.office
```

성공 표시: `Application startup complete.` / `Uvicorn running on http://127.0.0.1:8003`

> `--env-file .env.office` = "설정을 `.env.office` 파일에서 읽어라"는 뜻.
> 브라우저로 `http://127.0.0.1:8003`에 들어가면 `Not Found`가 나오는 것이 **정상**이다(첫 화면 주소가 없을 뿐).

### ② Frontend 5176 — 터미널 ② (새 터미널)

```powershell
cd frontend; node --env-file=..\.env.office .\node_modules\vite\bin\vite.js
```

성공 표시: `Local: https://127.0.0.1:5176/`
로그에 `http://localhost:5173`이 나오면 Office 모드가 꺼진 것이다 → §8 저장 여부와 `VITE_OFFICE_CANDIDATE=1` 확인.

### ③ Agent 8012 — 터미널 ③ (새 터미널)

```powershell
cd agent-service; ..\.venv\Scripts\python.exe -m dotenv -f ..\.env.agent run -- ..\.venv\Scripts\python.exe -B -m pm_commands.serve_office_http
```

성공 표시: **아무 로그 없이 커서만 대기.** (Agent는 로그를 일부러 거의 출력하지 않는다.)

> Agent는 `.env`를 자동으로 읽지 않는다. 그래서 `dotenv run`으로 `.env.agent`를 넘겨 실행한다.

---

## 10. 동작 확인

**포트 확인** (아무 터미널):

```powershell
Get-NetTCPConnection -State Listen -LocalPort 5176,8003,8012
```

세 포트가 모두 보이면 세 서버가 켜진 것이다.

세 서버가 정상 실행된 화면은 다음과 같다.

![세 서버 실행 성공 화면: 왼쪽 터미널 8003 Application startup complete, 가운데 5176 Vite 주소, 오른쪽 8012 대기, 위쪽 브라우저에 https://127.0.0.1:5176 HOPE / STUDIO 화면](images/run-local-success.png)

| 위치 | 확인할 것 |
|---|---|
| 왼쪽 터미널 ① | `Application startup complete.` / `Uvicorn running on http://127.0.0.1:8003` |
| 가운데 터미널 ② | `Local: https://127.0.0.1:5176/` |
| 오른쪽 터미널 ③ | 로그 없이 커서만 대기 |
| 위쪽 브라우저 | `https://127.0.0.1:5176`에 HOPE / STUDIO 화면 (8003 주소의 `Not Found`는 정상) |

**전체 흐름 확인** (서버가 켜진 것과 서로 통신하는 것은 별개):

1. https://127.0.0.1:5176 접속 → **ADMIN** 로그인
2. 문의함에서 프로젝트를 열고 **PM 명령** 실행
3. 결과가 나오면 Frontend → Backend → Agent → Backend(Reader) 전체 연결 완료

---

## 11. 종료와 재시작

- 각 터미널에서 **Ctrl+C**로 종료
- `.env.office`를 고치면 **①·② 재시작**, `.env.agent`를 고치면 **③ 재시작**
- 토큰을 바꾸면 **①·③ 모두 재시작**

---

## 12. 문제 해결

| 오류 메시지 (마지막 줄) | 위치 | 원인 → 해결 |
|---|---|---|
| `Explicitly select Supabase Office service mode` | ① | `P2_OFFICE_MODE`, `P2_DB_TARGET`이 `supabase`인지 확인 |
| `Set P2_OFFICE_PUBLIC_ORIGIN to the exact HTTPS browser origin` | ① | 값을 정확히 `https://127.0.0.1:5176`으로 |
| `Invalid Supabase Office target, role, port or CA setting` | ① | runtime 계정이 아님 / 포트·DB명 오류 / CA 파일 경로 오류 |
| `Office database connection or schema check failed` | ① | 비밀번호 오류 또는 연결 실패 |
| `Office service requires revision 0008_office_requirements_read` | ① | Office DB revision 불일치 → §3. 메시지가 0007을 요구하면 실행 중인 Backend의 소스 버전을 확인 |
| `...unsafe` / `...missing` / `...incomplete` | ① | runtime 계정 권한·RLS 설정 미완료 → 팀 담당자 |
| `Invalid Office PM service credentials` | ① | `.env.office`에 토큰 4개 누락 또는 32자 미만 |
| 화면에 `AI 실행 미연결` | ② | `.env.office`에 `P2_OFFICE_PM_ENABLED=1`이 있는지 확인 후 ② 재시작 (2026-12-10부터 Frontend가 이 값을 자동으로 따라감. 따로 끄려면 `VITE_OFFICE_PM_ENABLED=0`) |
| 로그에 `http://localhost:5173` | ② | `.env.office` 미저장 또는 Frontend 4줄 누락 |
| `Office HTTPS requires a local certificate and private-key file` | ② | `.pem` 경로 오류 → §5 |
| `node: .env.office: not found` | ② | `--env-file=..\.env.office` (앞에 `..\`) |
| `'mkcert' ... 인식되지 않습니다` | §5 | VS Code 완전 재시작 |
| `Invalid value for '-f' ... does not exist` | ③ | `.env.agent`가 루트에 없음 → §6 |
| `No module named 'httpx2'` | ③ | Agent 패키지 설치 → §2 |
| `BACKEND_ONLY_READER_KEY_NOT_ALLOWED` | ③ | `.env.agent`에서 `P2_OFFICE_READER_HMAC_KEY` 삭제 |
| `OFFICE_HTTP_AUTH_CONFIGURATION_REQUIRED` | ③ | `.env.agent` 토큰 3개·Audience 누락 |
| PM 명령 시 401/403 | 화면 | 두 파일의 토큰 3개가 서로 다름 → §7 다시 |

---

## 13. 실제 OpenAI 실행

실행할 PC와 비용 범위를 승인받은 다음 설정한다. Backend와 Agent는 모두 `P2_PM_MODEL_MODE=openai_live`를 사용한다. Backend에 기존 `P2_OFFICE_PM_EXECUTION_MODE`가 있다면 값이 일치해야 한다. Agent 전용 설정은 다음과 같다.

| Agent 설정 | 값 |
|---|---|
| `P2_PM_LIVE_EXECUTION_POLICY` | `controlled_multi_run` |
| `P2_PM_LIVE_APPROVED`, `P2_PM_MULTI_RUN_APPROVED` | 승인 후 각각 `1` |
| `OPENAI_MODEL` | `gpt-6.1-terra` |
| `OPENAI_API_KEY` | 해당 모델 접근이 승인된 프로젝트 키 |
| `P2_PM_MULTI_RUN_MANIFEST_SHA256` | 이 PC에서 사용할 승인 Manifest 파일의 SHA-256 |

Agent에는 Backend DB URI, `PGPASSWORD`, Reader HMAC 서명 키를 전달하지 않는다. OpenAI SDK는 시작 조건이 검사하는 `3.62.2`를 사용한다. OpenAI 인증 오류가 나면 공식 모델 목록과 모델 메타데이터 조회로 인증과 모델 접근을 각각 확인한다. `MODEL_AUTHENTICATION_FAILED` 발생 시 생성 요청을 반복하기 전에 키 전달과 권한을 확인한다.

### PC별 승인 Manifest와 원장

- 실행 저장소 루트의 `.release-local/r1-results/`에 `multi-run-approval.json`과 승인서가 참조하는 비용 증거 파일을 둔다. Manifest는 `execution_host`와 `multi-run-usage.sqlite3`의 절대 경로를 검증한다. 다른 PC나 Worktree로 전환할 때는 새 경로와 누적 비용·미정산 예약을 반영해 승인받는다.
- 승인된 PC에서 관리 절차로 `provision_approved_ledger(runtime_directory(), approved_sha)`를 한 번 실행하면 `multi-run-usage.sqlite3`와 `multi-run-provisioned.json`이 생성된다. Agent 시작은 기존 파일과 승인 해시·파일 식별자를 검증한다. 시작 명령으로 원장을 새로 생성하거나 다른 PC의 원장을 복사해 활성화하지 않는다.
- 같은 PC와 경로에서 다시 시작할 때는 기존 Manifest와 원장을 유지한다. 백업 복사본은 복구 증거로 보존한다. 실패한 Run의 예약을 해제하려면 정산 증거와 별도 승인이 필요하다. 관측 토큰 기반 추정액과 공급자 청구 확정액은 구분한다.

승인과 설정 검사가 끝나면 §9대로 Backend와 Agent를 시작한다. 실제 시연 실행은 승인된 횟수와 비용 범위 안에서만 수행한다.

---

## 14. 보안 수칙

- 실제 값(비밀번호·토큰·DB 주소)은 `.env.office`, `.env.agent`에만 둔다. 템플릿·README·커밋·캡처에 넣지 않는다.
- `.env.example`, 템플릿을 고친 뒤에는 커밋 전에 실제 값이 섞이지 않았는지 확인한다.
- 인증서 키(`*-key.pem`)는 저장소 밖(`C:\workspace\certs`)에 둔다. `.gitignore`도 `*.pem`, `*.key`를 제외한다.
