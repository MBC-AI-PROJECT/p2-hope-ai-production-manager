# 08 PM Orchestrator — Pre-Commit Review

> 이 문서는 수정 전 검토 기록이다. R1~R3 수정 및 최신 재검증 결과는 [BUGFIX_VERIFICATION.md](BUGFIX_VERIFICATION.md)에 기록했다. 아래 FAIL과 실측은 당시 결과로 보존한다.

2026-12-03 Asia/Seoul · **PRE-COMMIT REVIEW: FAIL**

기존 18개 테스트와 35개 시나리오는 다시 통과했다. 그러나 추가 경계 입력 3건에서 요구사항 위반을 재현했으므로 현재 상태의 commit을 권장하지 않는다. 이번 작업은 검토와 증거 작성이며 제품 기능·기존 테스트·공통 모듈을 수정하지 않았다. 이전 개발 보고서의 PASS는 당시 정해진 검증 세트의 결과이며 이 추가 검토를 포함하지 않는다.

## Git 및 범위

- branch: `feature/ai-pm-orchestrator`, HEAD `290525d572d3b1d772cf35f416984629aa52fec4`.
- dedicated worktree: `08_PM_ORCHESTRATOR`, upstream `origin/main`.
- tracked diff 및 staged diff 없음. 구현은 모두 untracked 신규 파일이다. 따라서 일반 git diff가 비어 있다는 사실을 변경 없음으로 해석하지 않았다.
- 최초 30개 untracked 파일을 전부 읽고 SHA-256 inventory와 파일별 no-index diff를 생성했다. diff 약 1.69 MB에는 중복된 실행 증거가 포함된다.
- 원래 08 파일은 검토 전후 동일함을 hash로 확인했다. 새 리뷰 문서/로컬 실행 자료만 추가했다.
- 수정 범위는 `agent-service/pm_orchestrator`, 전용 runner/test 및 `docs/pm-orchestrator`. backend/frontend/shared 변경 없음.
- 다른 worktree의 병행 미커밋 변경은 보존했다. Communication 회귀 실행 전후 상위 Python 파일 hash도 동일했다.
- commit, stage, push, merge, PR, deploy 없음.

## 발견 사항

### R1 · P1 · 답변 검증을 이벤트 종류로 우회 가능

위치: `agent-service/pm_orchestrator/orchestrator.py:144`의 clarification 분기 및 이후 Producer 배정.

```
pm, be, dispatcher = build(missing=True)
pm.handle(event('inquiry', be))
be.answer('2026-12-10')
be.clarification = None
pm.handle(event('inquiry', be))
```

실측: Producer 1회. 답변 연결 근거가 없는 clarification 대기 run의 재개라면 0회여야 한다. 현재는 `kind == clarification`에서만 답변/이전 snapshot을 검사하므로 inquiry가 이 검사를 건너뛴다. Backend planning snapshot을 신뢰하는 것과 기존 대기 checkpoint의 답변 연결 요건은 구분해야 한다.

필요 조치: 이벤트 이름뿐 아니라 현재 대기 checkpoint를 기준으로 재개 증거를 확인하고 다른 이벤트 이름의 우회 회귀 테스트를 추가한다. 이번에는 수정하지 않았다.

### R2 · P2 · B29 결과 참조 null 수용

위치: `orchestrator.py:213` correlation 검사.

```
pm, be, dispatcher = successful_review()
be.transition['result_ref'] = None
pm.handle(event('b29_result', be))
```

실측: Estimator 1회, payload의 `b29_result_ref = null`. request_id 검사는 남아 있으므로 B29 승인 전체가 우회되는 문제는 아니다. 그러나 필수 Handoff 결과 참조가 없는 성공을 허용한다. 기대 배정은 0회.

필요 조치: event/result 참조의 비어 있지 않은 식별자 검증과 null/빈 문자열 회귀 테스트. 이번에는 수정하지 않았다.

### R3 · P2 · 비정상 최상위 이벤트가 안전 처리 밖에서 예외 발생

위치: `orchestrator.py:87`의 `event.get`.

`pm.handle(None)` 실측: `AttributeError`. blocked 응답으로 처리해야 하는 입력이 try 경계 밖에서 실패한다. list 등도 동일한 구조적 위험이 있다.

필요 조치: 최상위 타입/필수 필드 검증을 예외 경계 앞에서 안전하게 수행하고 오류 입력 테스트 추가. 이번에는 수정하지 않았다.

### 기타 코드 검토

- project/current plan/review/accepted option A/hash/fingerprint/request-response/revision+1의 정상 B29 gate 검사는 존재한다.
- 공식 7종 Producer 결과 경로에는 Estimator 직접 배정이 없다. GO나 저장 receipt만으로 인계하지 않는다.
- Event ID replay와 별도 task key가 같은 인스턴스의 중복 배정을 막는다. unknown dispatch 자동 재시도 차단 및 cancelled 유지 테스트 통과.
- memory-only, 다중 프로세스·재시작 복구 미지원은 기존에 명시한 제한사항이다.
- `contracts.copied()` 미사용 helper와 receipt 테스트의 동일 project_id 대입 중복은 낮은 우선순위 정리 대상이며 이번에는 보존했다.

## 실제 테스트 결과

| 범위 | 실행 | PASS | FAIL/ERROR |
|---|---:|---:|---:|
| 기존 PM unittest | 18 | 18 | 0 |
| 기존 PM 시나리오 행 | 35 | 35 | 0 |
| 고정 05 SHA 최소 의존성으로 PM 재현 | 18 + 35행 | 모두 | 0 |
| Communication | 11 | 11 | 0 |
| Agent Runtime | 5 | 5 | 0 |
| Communication Harness | 22 | 22 | 0 |
| Backend Adapter Mock | 25 | 25 | 0 |
| Agent Service Mock | 22 | 22 | 0 |
| 추가 코드 리뷰 경계 probe | 3 | 0 | 3개 문제 재현 |

Communication 합계 85개. 전체 Communication suite/실제 서버/Frontend/유료 모델은 실행하지 않았다. 현재 05 작업 트리의 위 5개 모듈만 실행했으므로 고정 commit 전체 회귀 결과로 확대 해석하지 않는다.
Python 3.12.10, jsonschema 4.25.1, referencing 0.37.0, httpx2 2.17.0. 신규 설치 없음.

PM 재실행:
```
python -B agent-service/run_pm_offline.py --communication-service <05-agent-service> --output docs/pm-orchestrator/precommit-local/pm
```

로컬 전용 검토/회귀:
```
python -B docs/pm-orchestrator/precommit-local/review_checks.py
```

PM guard와 Communication 검토 wrapper의 예상치 못한 I/O 시도 모두 0회. Communication은 실제 httpx2 HTTP/AsyncHTTP transport, DNS, create_connection, subprocess 및 sqlite 진입을 차단했다. Windows asyncio 내부 socketpair는 허용했다. MockTransport만 사용했으며 실제 DB/외부 발송/유료 API 호출 없음. 이 wrapper를 모든 임의 코드의 OS 보안 sandbox로 주장하지 않는다.

실행 자료: `precommit-local/pm/20261203T173133674197+0900`, `precommit-local/pinned-reproduction/20261203T173347956476+0900`, `precommit-local/communication_tests.txt`, `precommit-local/review_checks.json`.
공유용 요약: [PRE_COMMIT_EVIDENCE.json](PRE_COMMIT_EVIDENCE.json). 로컬 경로를 제거한 35개 실제 시나리오 행과 추가 probe 결과를 포함한다.

## 보안 및 파일 포함 위험

30개 원본 신규 파일 전체의 credential 모양/문자열 할당/signed URL 패턴 검사: 0건. Python 제품 코드에 개인 절대 경로 상수 없음. 스캔은 알려진 패턴 기반 검사로 모든 비밀정보 부재를 수학적으로 보장하지 않는다.

- raw report의 executable/command와 실패 traceback에는 개발자 로컬 절대 경로가 있다. 실행 의존성은 아니지만 커밋에서 제외할 메타데이터다.
- 기존 한국어 개발 보고서와 DRIVE_VERIFICATION에는 작업자 이름/계정 이메일, 로컬 경로 등 공개에 불필요한 메타데이터가 있다. 실제 고객 개인정보나 credential로 판정하지 않았지만 공유 최소화를 위해 원본은 로컬/공식 Drive에 보존하고 Git용 정리본만 선별한다.
- `.env`, `.venv`, `.vscode`, sqlite DB는 기존 gitignore에서 제외된다. 실제 해당 환경 파일을 추가하지 않았다.
- `evidence/`, `precommit-local/`은 기존 gitignore에서 제외되지 않는다. `git add .`를 쓰면 과거 실패/중복 report, 임시 05 복사본, raw diff까지 포함된다. 이번 검토에서 삭제·ignore 설정 변경·stage는 하지 않았다. 명시적인 allowlist가 필요하다.
- 기존 README는 Git에서 제외할 원본 보고서를 상대 링크로 가리킨다. 커밋 전 이 링크를 공식 Drive 또는 정리본으로 갱신해야 한다.

## 공식 fixture 보존

3종 모두 이전에 Drive bytes를 검증해 기록한 SHA-256과 동일하다. Backend `1eb00177a11a8fde22b75410d0d1b9bd20926a42` 원본과 JSON 내용도 다시 일치했다. 원격 Drive가 이후 수정됐는지 새로 조회한 검사는 아니다.

| 파일 | SHA-256 | 결과 |
|---|---|---|
| openapi.json | 206d488a2808245bd2744624d5d1ffcfbf65fabefa650831c1f94f586ea42380 | 원본 유지 |
| producer_expected.json | 6023450b48f8ff1c84dfb61260e2fa045e70d3fad60367475fac706237a460cf | 원본 유지 |
| plan_expected.json | a9ed3b172368abb5d03745438e2fb896d6280c58835d5fd4f4c1e27290660037 | 원본 유지 |

`b29_success_synthetic.json`은 별도 PM 합성 자료다. 공식 3종 또는 실제 Backend 성공 결과로 분류하지 않는다.

## 외부 runtime 재현성과 협의

`agent_runtime.py → communication_agent.AgentError → jsonschema/referencing` 의존 관계다. PM 자체만 새 clone하면 05 모듈이 없어 실행할 수 없다. 두 파일만의 독립 공통 패키지는 아직 없다.

고정 05 SHA `9f082822bbcdd71665c4f7ede1c9c06d4cbe0fa4`에서 두 모듈을 **검토용 임시 폴더**에 추출하고 이름이 다른 경로를 `--communication-service`로 지정했다. 기존 05 가상환경에서 PM 18개/35행을 모두 통과했다. 현재 runtime/communication_agent의 정규화 본문도 해당 SHA와 일치했다. 따라서 특정 개발자 디렉터리명에 하드코딩된 의존성은 없다.

팀원 재현 절차: 08 source와 고정 05 checkout을 각각 확보 → Python 3.12 및 기록된 jsonschema/referencing dependencies 준비 → 임의의 05 agent-service 경로를 CLI에 전달. 실제 다른 OS/깨끗한 새 venv 설치 시험은 NOT_TESTED. 이번 임시 추출 파일은 제품에 복제한 공통 모듈이 아니며 Git 제외 대상이다.

팀 협의: import 경로 우선순위와 module 이름 충돌 방지, 재사용 모듈 배포/버전 고정, 최소 dependency 문서, 공통 error/runtime 패키지 소유권. 공유 모듈 변경은 수행하지 않았다.

## 우선순위 및 커밋 판단

1. **커밋 전 P1/P2:** R1~R3 수정과 명시적 회귀 추가. 기존 18개/35행 재실행. Git용 문서 경로/계정 정리와 README 링크 수정. raw evidence 선별.
2. **실제 통합 전 P1:** 05 runtime 배포·버전 계약, 06/07 handoff schema, 인증된 human identity와 Backend B29 provenance, 전이 전 snapshot/input_current 의미를 확정.
3. **운영 전 P1:** durable run/event/outbox, crash recovery, 다중 worker 멱등성과 권한 검증.
4. **P2:** 장기 event retention/capacity, CI clean-checkout 재현, 실제 TEST Backend 및 Frontend 교차 검증.

권장 commit message(수정·재검증 후):
```
feat(pm): add deterministic offline orchestration and verification
```

Commit 포함·제외 목록: [COMMIT_SCOPE.md](COMMIT_SCOPE.md). 이 목록은 stage 실행이 아니며 현재 FAIL을 승인으로 바꾸지 않는다.
