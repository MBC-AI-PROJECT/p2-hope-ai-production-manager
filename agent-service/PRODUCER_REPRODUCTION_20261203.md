# Producer 독립 환경 재현 안내

2026-12-03 · 현재 상태: 기존 환경 실행 검증 PASS / 새 독립 환경 재현 NOT_TESTED.

## 관측한 환경

기존 실행은 인접 Communication worktree의
`p2-hope-ai-production-manager/agent-service/.venv/Scripts/python.exe`를 사용했다.
Python 설치 원본은 사용자 Python312이며 프로젝트 소스를 그 경로에 저장하지 않았다.
이번 checkpoint 준비에서 실제 Python 및 importlib.metadata를 읽어 다음을 확인했다.

| 항목 | 실제 관측 버전 | 용도 |
|---|---|---|
| CPython | 3.12.10 | 실행 환경 |
| jsonschema | 4.25.1 | Draft202012Validator/FormatChecker |
| referencing | 0.37.0 | communication_agent.py의 Unresolvable 직접 import |
| httpx2 | 2.17.0 | MockTransport 기반 오프라인 저장·조회 |

지금까지 Producer worktree에는 requirements 파일이 없었다.
이번 `requirements-producer.txt`는 위 관측값을 기록하는 Producer 전용 명세다.
공유 requirements.txt를 만들거나 수정하지 않았다. 공유 .venv 수정/패키지 설치/업그레이드 없음.
실행 코드·Fixture·기존 테스트 파일·설치 의존성 버전은 변경하지 않았다.
따라서 기존42/211 테스트를 반복하지 않았으며, 이 문서가 새 테스트 PASS를 주장하지 않는다.

직접 의존 패키지만 고정했다. transitive lockfile이 아니므로 하위 의존성까지 기존 환경과
완전히 동일하다는 보장은 없다. Communication 전체211 테스트에는 그 커밋의 별도 SDK/서버
의존성이 필요하며 이 Producer 명세만으로 전체211 실행 환경을 구성한다고 주장하지 않는다.

## FormatChecker 한계

기존 환경에서 등록된 format은 date, email, idn-email, idn-hostname, ipv4, ipv6,
regex, time, uuid였다. 별도 RFC date-time/URI 검증용 선택 패키지는 확인되지 않았다.
따라서 기존 PASS를 모든 date-time/URI 형식의 엄격한 검사 성공으로 확대하지 않는다.
이번에는 `jsonschema[format]` 등 추가 의존성을 설치하거나 검사 의미를 변경하지 않았다.
선택 패키지를 추가하려면 별도 변경으로 검토하고 영향받는 테스트를 수행해야 한다.

## 새 환경 재현 절차 — 실행하지 않은 안내

Producer worktree의 `agent-service`에서 실행한다. 기존 공유 .venv를 대상으로 하지 않는다.
아래 명령은 별도 승인된 환경에서 사용한다. 이번 checkpoint에서 실행한 명령이 아니다.

```powershell
py -3.12 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements-producer.txt
& .\.venv\Scripts\python.exe -B verify_producer_plan.py
```

설치에는 패키지 저장소 또는 사전 준비된 wheelhouse가 필요하다. 설치 성공/깨끗한 환경에서
실행 성공은 NOT_TESTED. 새 환경의 Python 버전·해결된 transitive 버전·실행 결과를 별도 기록한다.
검증 자체는 외부 LLM/Backend/DB 없이 MockTransport로 수행된다.
직접 unittest만 실행할 때는 같은 agent-service 위치에서 다음을 사용한다.

```powershell
& .\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_producer_plan_mapping.py -v
```

`verify_producer_plan.py`는 다음 Git 객체도 읽는다. shallow/single-branch clone에는 없을 수 있다.

- Communication: `1b6b6a7a78b708c55d0826d1711cca659c908c93`
- Backend: `1eb00177a11a8fde22b75410d0d1b9bd20926a42`

확인: `git cat-file -t <SHA>`. 없으면 팀이 제공한 bundle 또는 승인된 기준 이력을 확보해야 한다.
이번 작업에서는 fetch/pull 또는 원격 변경을 하지 않았다. 고정 커밋 확보 실패를 Fixture 성공으로 대체하지 않는다.

## 원형·줄바꿈 보존

공식 JSON/재사용 코드의 SHA-256 및 기록된 실행 코드 해시는 그대로 유지해야 한다.
현재 Git core.autocrlf=true이므로 이번 stage에는 명령 단위 `-c core.autocrlf=false`를 사용해
원본 bytes를 index에 저장하고 각 staged blob을 로컬 원본 bytes와 비교한다.
지속 Git 설정이나 다른 worktree 설정은 바꾸지 않는다.
새 clone/checkout 시에도 줄바꿈 변환을 비활성화하거나 검증된 bytes를 보존해야 하며,
기존 checkout에서 설정만 바꿨다고 이미 변환된 파일이 자동 복구되지는 않는다.
공유 .gitattributes 채택은 팀 통합 시 협의할 사항이다.

## 공통 모듈 출처와 통합

세 파일 모두 같은 repository 상대 경로의 Communication 고정 commit 원본이다.

- agent-service/communication_agent.py: read_json/validate/AgentError 재사용.
- agent-service/agent_runtime.py: canonical_hash 재사용, 로컬 요청 지문 용도.
- agent-service/model_adapter.py: 공급자 중립 인터페이스/ScriptedFake 보존, 현재 Mapper에서는 미호출.

고정 원본: https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/commit/1b6b6a7a78b708c55d0826d1711cca659c908c93

현재 Producer 코드의 로컬 import에는 별도 Communication의 agent_service/backend_adapter가 없다.
그러나 Python 실행 환경은 공유했으므로 완전한 환경 격리는 아직 검증하지 않았다.
향후 승인된 Communication 기준이 포함된 별도 통합 브랜치에서 공통3개를 비교하고,
동일 파일은 중복 구현으로 취급하지 않는다. 현재 Communication 미커밋 변경은 통합 대상에 자동 포함하지 않는다.
