# Negotiator P0 Offline — 팀 인계

독립 Offline 분석·사람 검토·Proposal·Mock Handoff 구현이다. 운영 승인과 전체 프로젝트 DONE을 의미하지 않는다.
[최종 Release 및 이진욱님 인계](docs/release_20261207.md), [Drive19개 게시 목록](docs/release_drive_index_20261207.md), [영어 CHANGES](../CHANGES.md)를 기준으로 한다.

기존 승인된 Python3.12 환경과 `../requirements-negotiator-step02a.txt`를 사용한다. 가상환경은 배포하지 않는다.
저장소 루트에서 새 Journal 경로를 사용한다.

```powershell
& ./agent-service/.venv/Scripts/python.exe -B agent-service/negotiator/tools/negotiator_cli.py --db agent-service/negotiator/.local/team-demo.sqlite3 demo all
& ./agent-service/.venv/Scripts/python.exe -B agent-service/negotiator/tools/run_step02c_tests.py
& ./agent-service/.venv/Scripts/python.exe -B agent-service/negotiator/tools/run_step03_business_qa.py --output agent-service/negotiator/evidence/team-business-new.json
& ./agent-service/.venv/Scripts/python.exe -B agent-service/negotiator/tools/run_step03_supplemental.py --output agent-service/negotiator/evidence/team-supplemental-new.json
```

`.local` 디렉터리가 없으면 실행 전에 생성한다. 출력 파일은 기존 증거와 겹치지 않는 새 이름을 사용한다.
구체적인 analyze/review/current/handoff/trace 명령은 [CLI Guide](docs/step02c_cli_guide.md)를 따른다.
합성 Review는 실제 사람 인증이 아니다. 세 권한 플래그는 항상 false이며 Mock 수신은 dispatch가 아니다.

SOURCE_HANDOVER·MASTER 사본·환경 기록·과거 대용량 QA 증거는 로컬 보존하며 게시에서 제외했다.
기존 기술 문서의 과거 evidence/원문 링크는 로컬 감사 이력이며 배포 파일의 존재를 뜻하지 않는다.
현재 재현 명령은 위 명령과 Release 보고서를 우선한다. 신규 머신 설치·팀원 직접 재현은 NOT_TESTED다.
