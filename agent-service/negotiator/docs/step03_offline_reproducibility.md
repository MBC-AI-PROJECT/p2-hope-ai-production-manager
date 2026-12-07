# STEP03 Offline Reproducibility Report

개발자 측 독립 실행 재현 PASS. 팀원의 실제 재현/권한 검토를 대체하지 않는다.

```powershell
& ./agent-service/.venv/Scripts/python.exe -B agent-service/negotiator/tools/negotiator_cli.py --db agent-service/negotiator/.local/step03-demo.sqlite3 demo all
& ./agent-service/.venv/Scripts/python.exe -B agent-service/negotiator/tools/negotiator_cli.py --db agent-service/negotiator/.local/step03-demo.sqlite3 demo all
& ./agent-service/.venv/Scripts/python.exe -B agent-service/negotiator/tools/run_step03_business_qa.py --output agent-service/negotiator/evidence/step03_qa_new_run.json
& ./agent-service/.venv/Scripts/python.exe -B agent-service/negotiator/tools/run_step03_security.py --output agent-service/negotiator/evidence/step03_security_new_run.json
```

위 상대경로는 재현용 예시다. 실제 실행은 같은 CLI 인수와 새 TemporaryDirectory DB를 사용했고 evidence의 command 배열에 정확한 경로를 기록했다.
업무 QA에서는 43개 독립 CLI 명령을 실행했다. 최초/반복 demo all 2회, 8개 프로젝트의 4종 조회 32회, 개별 Scenario 9회다.
각 명령은 프로세스 종료 후 다음 프로세스에서 DB를 다시 읽었다. Analysis/Review/current/Proposal/Trace 보존과 수신 중복 방지를 확인했다.
JSON stdout은 실제 파싱하고 권한 false·외부 계수0·예상 exit code를 검사했다. CLI Guide만으로 명령 구성이 가능했으며 제품 명령 수정은 필요하지 않았다.
추가 audit 차단 프로세스 4회는 별도 DB에서 수행했다. 오류 입력에서도 외부 시도가 없었다.
H20/R18 및 Migration Rollback/반복 시험, 실제 commit 전후 subprocess 종료 시험을 다시 실행했다. 이전 증거/원문은 보존했다.
임시 SQLite는 .local 아래에서만 생성·정리한다. 기존 DB를 삭제하거나 공유 DB를 사용하지 않았다.

Python 3.12.10, 기존 의존성: attrs 26.1.0, jsonschema 4.25.1, jsonschema-specifications 2025.9.1, pip 25.0.1, referencing 0.37.0, rfc8785 0.1.4, rpds-py 2026.9.1, typing_extensions 4.16.0.
패키지 설치·전역 PATH·Windows 권한·방화벽 변경 없음. Python 실행은 기존 전용 환경의 제한적 권한 실행을 사용했다.
공식 배포/운영 인증/팀원 계정의 실행은 NOT_TESTED다.
