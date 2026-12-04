# Producer LIVE Experiment Safety Gate — V0.1

2026-12-04 KST | TEAM HOPE | 김형석 × CT × Codex

상태: 오프라인 구현/검증 PASS. 실제 유료 모델·Backend·DB·B12 RAG·사람 검토 생성·B29/B14는 미실행. 실제 모델 판단 및 보호된 LIVE 저장소 설정은 NOT_TESTED. 공동통합 REVIEW_REQUIRED. 이 문서는 실행 승인이 아니다.

## STEP07 Push 완료 기록

사용자가 VS Code PowerShell에서 직접 Push했다. 이번 작업 시작 시 GitHub 연결 도구의 실제 ref GET과 로컬 HEAD를 대조하여 양쪽 모두 `44e02c4cddef9c0d2c0e92f68bb99808276d006f`임을 확인했다. Branch `feature/ai-producer-agent`.

[게시된 기준 Commit](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/commit/44e02c4cddef9c0d2c0e92f68bb99808276d006f). 기존 STEP07 NOT_PUSHED 보고서와 Drive 영수증은 역사적 기록으로 그대로 보존한다. 본 STEP08 변경은 아직 커밋/Push하지 않았다.

## 구현 구조와 변경 범위

작업 루트: `C:\WORKSPACE\MBC AI 데이터 저널리즘 PROJECTS\프로젝트. 2_AI_PRODUCTION_MANAGER\06_PRODUCER_AGENT`. 이하 경로는 `agent-service/` 기준.

| 파일 | 구분 및 역할 |
|---|---|
| producer_live_safety.py | 신규. 실험 승인 범위, UUID, private 저장소, 프로세스 lock, 원장, deadline |
| producer_live_adapter.py | 변경. 실제 HTTP 필수 gate, 요청 전 예약/dispatch, 남은 timeout, usage 기록 |
| producer_live_experiment.py | 변경. 새 실험 승인 envelope, private 승인파일, batch 외부 timeout, 순차 실행 |
| producer_live_runtime.py | 변경. 오류/취소 시 gate halt; 잘못된 도구 객체에서도 안전한 실패 보고 |
| tests/test_producer_live_safety.py | 신규. 가짜 승인·Stub·별도 프로세스 포함45개 테스트 |
| verify_producer_live_safety.py | 신규. 신규/회귀 분리, 개별 결과, 명령/시간/exit/해시, 영향 범위 기록 |

기존 producer_runtime.py, producer_runtime_tools.py, SavePlan Mapper, Provider 순수 Schema helper, 원본 Producer Schema/Fixture, 기존165개 테스트 및 공식 문서는 수정하지 않았다. 기존308파일 중305개 hash 동일, 위 승인된 기존3파일만 변경. 변경 전3파일의 기준44e02c4 원문은 각 검증 evidence의 baseline-source/*.v03.txt로 보존한다. 이전부터 보호하던212개도 모두 동일하다. 다른 worktree/공유환경 수정, 의존성 추가 설치, Git add/commit/push/PR/merge 없음.

## 1. 영구 승인 소진

모든 실험 승인에 UUIDv4 experiment_id를 요구한다. 모델/provider, 사례 input 및 Mock Backend hash, limits, 전체 budget, batch_seconds, 가격 기준일, 관련 실행 코드 hash를 scope_hash로 묶고 승인 여부·만료·운영자참조를 검사한다. 기존 사례별 Approval 검사도 유지한다.

첫 요청 예약 시 동일 ID의 OS 파일 lock을 확보하고 `.consumed.json` marker를 O_EXCL로 생성·flush·fsync한다. 이어 `.ledger.json`을 원자 교체로 저장하고 요청 예약을 반영한다. 유료 전송은 이 작업 완료 후에만 가능하다. marker는 오류·취소·Timeout·강제종료 후에도 남는다. 자동 삭제·복구·재활성화 경로 없음.

동일 프로세스 소유 객체만 이어서 요청할 수 있다. 다른 객체/새 프로세스/동시 프로세스는 소진된 승인으로 실행할 수 없다. process PID 및 owner nonce를 확인한다. Windows msvcrt byte lock(비Windows fcntl)과 객체 thread lock으로 직렬화한다. lock 경합 시 대기 재시도 대신 실패한다. 프로세스 강제 종료로 OS lock이 풀려도 marker와 원장은 남아 재사용을 차단한다. 재실험에는 새로운 사람 승인과 새 experiment_id가 필요하다.

marker만 있고 원장이 없거나, JSON/체크섬/필드/범위가 손상되면 fail closed. 소진 marker는 단독으로도 자동 복구를 금지하는 증거다. 실제 HTTP client를 열기 직전 원장의 소유자·요청 dispatch 상태를 다시 읽어 확인한다.

## 2. 영구 예산 원장

각 요청에 순번, 사례 hash, reserved_usd, reserved/dispatched 상태, 별도 usage를 기록한다. 매 요청마다 디스크 상태에서 사례별 요청수/예약합계와 전체 요청수/예약합계를 다시 계산한다. 임시 파일에 flush/fsync 후 동일 볼륨 os.replace, 검증된 요청만 dispatch로 기록하고 전송한다.

사례 USD1.30/5요청, 전체 USD3.00/10요청 후보 상한을 확대하지 않았다. 새 프로세스에서 원장 합계를 읽어 진단할 수 있으나 소유권을 가져오거나 승인 실행을 재개할 수 없다. 재시작 후 같은 실험의 예산을0으로 초기화하는 경로가 없다. 동시 프로세스 소비 경쟁과 동시 thread 예약 경쟁을 테스트했다.

예약은 보수적 입력 추정 `2×UTF-8 payload bytes+4096` 및 최대 출력 token을 가격 snapshot에 곱한 값이다. 실제 usage 기반 추정금액은 별도 필드로 저장한다. Timeout·취소·응답불명·사용량 기록 실패는 예약을 환급하지 않고 불확실 요청으로 남긴다. 서버가 과금했는데 usage를 받지 못할 수 있다. usage가 예약보다 큰 경우에도 알고 있는 usage를 먼저 보존한 후 중단한다. 원장은 권위 있는 청구서가 아니다.

## 3. Batch Timeout

기존 요청30초·사례120초는 유지. 전체 실험에 monotonic clock 기반240초 초기 후보를 추가하고 승인 scope에 포함한다. 다음 요청의 timeout은 `min(30, batch remaining)`으로 줄인다. 예약 및 dispatch 전, HTTP 직전, 사례 사이에 deadline을 검사한다. CLI의 전체 asyncio timeout도 적용한다. 동기 검증·디스크 저장이 진행되는 동안 즉시 강제 선점할 수는 없지만 완료 후 deadline 초과를 확인해 추가 요청을 차단한다.

입력200000/출력8192는 여전히 요청별이며 별도의 누적 token counter는 없다. 호출수·누적 예약 비용으로 누적 실행을 제한한다.240초는 현재 검토 후보일 뿐 실제 실행 승인 시 확정해야 한다. 코드에는0초 초과240초 이하의 별도 batch 설정이 있다.

## 보호된 저장소와 보안

실제 root는 `%LOCALAPPDATA%\TEAM_HOPE\ProducerLiveSafety` 하나로 제한한다. 생성/ACL 설정은 운영자가 수행하며 코드는 LIVE에서 없는 디렉터리를 자동 생성하지 않는다. Windows 디렉터리는 inheritance가 해제되고 현재 사용자·SYSTEM·Administrators 외 허용 ACL이 없어야 한다. symlink/junction 경로를 거부한다. 실제 승인 JSON도 이 root 바로 아래 일반 파일(최대64KiB)이어야 한다. 테스트용 저장소는 명시적 test_only이며 실제 HTTP 경로에서 거부한다.

이번에는 실제 root/승인파일/API Key를 만들거나 읽지 않았다. 테스트에서는 ignored `agent-service/temp/safety-fake-*`의 가짜 승인과 원장만 사용했고 테스트 종료 시 해당 임시 디렉터리를 정리했다. 테스트 assertion 결과만 공유하며 가짜/실제 실행 원장 자체는 GitHub/Drive에 넣지 않는다. 키는 승인 후 사용자가 보호된 프로세스 환경변수로 설정하며 Context/로그에 넣지 않는다.

운영자 준비 절차: 고정 root를 최초1회 생성 → Windows 보안 설정에서 상속 중단 및 현재 사용자/SYSTEM/Administrators만 접근 허용 → 상위 경로가 link가 아닌지 확인 → 승인 후 운영자 승인파일을 그 root에 저장. 이미 있는 marker/ledger를 삭제·이동하거나 새 root로 바꿔 재사용하지 않는다. 실제 Windows ACL provisioning 및 실제 파일 권한 검증 성공 경로는 NOT_TESTED이며 최초 LIVE 전 확인 대상이다. 단위 테스트에서는 부적절한 경로/ACL 거부를 검증했다.

## 검증 결과와 실행 명령

Producer 전용 Python3.12.10 .venv 사용, 추가 패키지 없음. 신규45PASS, 기존 회귀165PASS(준비49/Runtime41/Mapper42/Hardening33). 서로 다른210개 테스트 범주를 확인했으며 반복 실행 횟수를 새로운 테스트 수에 더하지 않는다.

| 실행 | 실제 결과 |
|---|---|
| 최초 신규 suite |32PASS/1ERROR. Mock-only 거부 후 로그 속성 접근 결함 발견, 수정 |
| 전체 검증 | 신규40PASS + 기존165PASS, exit0,79.561065초 |
| 추가경계 검증 첫 시도 |44PASS/1FAIL. 0.1초 timeout이 Mock preflight 중 끝나 전송횟수 기대와 불일치 |
| 최종 경계 검증 | 신규45PASS(4.842939초)+준비회귀49PASS(17.815077초), 전체23.196922초, exit0 |

마지막 변경은 승인파일 위치 검사·HTTP 직전 원장 검사·CLI deadline 확인이었다. 기존 Runtime/Mapper/Hardening 및 wrapper는 전체 검증 이후 변경하지 않아116개는 반복하지 않고 해시와 이전PASS 보고서로 연결했다. 최종 report의 carried_regression에 근거가 있다. 마지막 timeout 테스트는 제품 시간을 늘린 것이 아니라 가짜 batch2초/Stub5초로 바꾸어 첫 요청 중 취소와 두 번째 사례 차단을 실제 검증했다.

신규 검증 범위: 동일/새 프로세스 승인 재사용, 두 프로세스 동시 소비, 강제종료 후 marker/예약 보존, 만료·변경 scope, 재시작 조회, 사례/전체 비용·횟수, 동시 예약, JSON/체크섬/누락/부분쓰기·fsync 실패, 별도 usage/no-refund, 중복dispatch, batch/request timeout·추가요청 차단, 취소, 미승인LIVE, legacy 승인만으로 실행 차단, test_only로 HTTP 우회 차단, Mock-only, private 승인파일 위치 및 손상 검사. 부모 테스트의 차단된 외부 socket 시도0. 자식 테스트도 connect 차단하며 실제모델/Backend/DB/RAG 호출0.

cwd는 agent-service:
```powershell
.venv/Scripts/python.exe -B verify_producer_live_safety.py
.venv/Scripts/python.exe -B verify_producer_live_safety.py --boundary-only --previous-report evidence/producer-live-safety-20261204T161428301838+0900/report.json
```

최종: `evidence/producer-live-safety-20261204T161748937700+0900/report.json`.
전체 회귀: `evidence/producer-live-safety-20261204T161428301838+0900/report.json`.
실패 기록도 별도 timestamp 및 evidence/live-safety-20261204/에 보존한다. 보존 baseline308개는 evidence/live-safety-20261204/before.json이다.

## 첫 LIVE의 최종 승인 조건

1. 사용자 명시 승인으로 provider/model, L03-01/03 합성 전송 범위, 계정 사용 가능 여부와 최신 가격 확인.
2. 요청30초/사례120초/batch240초, 요청별200000/8192 token, 사례5요청·20Mock도구, 전체10요청, 예약USD1.30/3.00, retry0를 승인 scope와 일치시킴.
3. 보호된 고정 root와 ACL 확인. 새로운 UUID, scope_hash, 만료, operator reference가 있는 실험 승인 및 기존 사례별 승인을 함께 운영자가 작성. 이전 승인 형식만으로는 실행 불가.
4. 코드/입력/Mock 데이터가 바뀌면 prepare의 scope_hash가 달라지므로 새 검토·승인 필요. 승인된 experiment와 사례 설정을 동일하게 사용하고 이미 소비된 승인 복구 금지.
5. 실제 Key는 로컬 보호 환경에만 설정, Backend는 Mock-only 유지. 결과는 REVIEW_REQUIRED/estimate false 및11항목 Human Rubric 검토. 모델 판단·사람 점수는 현재 NOT_TESTED.

준비 명령은 false candidate와 scope만 출력한다(이번 STEP08에서는 테스트 내부만 검증):
```powershell
.venv/Scripts/python.exe -B producer_live_experiment.py --mode prepare --provider openai --cases 1 3 --batch-seconds 240
```
실제 승인 JSON 형식은 `{"experiment": <승인 후 experiment_binding>, "cases": <승인 후 bindings>}`이며 자동으로 approved=true로 바꾸지 않는다. prepare와 live에서 같은 batch 인수/설정과 생성된 hash를 사용한다.

향후 승인 후 명령 형식이며 이번에는 실행하지 않는다:
```powershell
.venv/Scripts/python.exe -B producer_live_experiment.py --mode live --provider openai --cases 1 3 --batch-seconds 240 --approval-file <protected-root의-승인파일>
```

## 남은 한계

단일 호스트·안정적인 로컬 파일시스템 전제. 네트워크 공유 파일시스템/분산 lock 미검증. fsync와 원자 replace를 사용하지만 OS/디스크 전원 장애에서의 절대 내구성을 보장하지 않는다. marker를 먼저 보존하므로 불완전 저장은 자동 재개 대신 중단한다. 체크섬·소유 nonce는 암호학적 사람 인증이 아니며 사용자/admin이 원장을 삭제하거나 승인파일/코드를 악의적으로 수정하는 것까지 방어하지 않는다. OS lock의 비Windows 분기는 미실행이다. 승인 만료는 전송 시점 검사이며 이미 전송된 공급자 요청의 비용을 되돌리지 않는다. 로컬 예약은 실제 청구 상한을 보장하지 않는다.

공식 Drive에는 기술보고서/개발일지/최종report/Manifest/비민감 증거ZIP만 저장한다. 정확한 이름·부모·크기·MD5·SHA256 검증 영수증은 PRODUCER_LIVE_SAFETY_DRIVE_RECEIPT_20261204.json으로 별도 작성한다. 이 문서의 작성만으로 저장 완료를 주장하지 않는다.
