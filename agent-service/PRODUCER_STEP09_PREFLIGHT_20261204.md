# STEP09 Safety Checkpoint / Final Preflight

2026-12-04 KST · TEAM HOPE · 김형석 × CT × Codex

기준 HEAD: 44e02c4cddef9c0d2c0e92f68bb99808276d006f. STEP07 사용자 Push 성공 기록을 유지한다. 과거 NOT_PUSHED 문서는 역사적 기록이다.

기존 Safety 45 + Preparation 49 + Runtime 41 + Mapper 42 + Hardening 33 = distinct 210 PASS. 마지막 경계 재실행 94 PASS와 해시 연결된 이전 116 PASS를 구분한다. STEP09에서는 테스트를 반복하지 않았다. 실제 유료/Backend/DB/RAG 요청은 0회이며 공동 통합은 REVIEW_REQUIRED다.

## Prepare

agent-service에서 실행:
```powershell
.venv/Scripts/python.exe -B producer_live_experiment.py --mode prepare --provider openai --cases 1 3 --batch-seconds 240
```
PREPARED_NOT_EXECUTED. 모든 approved=false. prepare 분기는 HTTPTransport 생성 이전에 반환한다. 승인 파일은 생성하지 않았다. 원시 false binding 출력은 ignored temp/step09-prepare.json에만 보존하며 공유하지 않는다.

Scope SHA256: `542b846f554b27a3394077533ca626a96797164f99746e7b290cde21dd7a57c2`.
STEP07에는 실험 전체 scope가 없었다. 새 scope는 batch_seconds=240.0 및 연결 코드 9개 해시를 포함한다. 사례 입력/Backend/limits/budget hash는 기존과 같다. Prepare와 향후 live 모두 명시적 --batch-seconds 240을 사용한다(기본 정수 240과 CLI float 240.0의 canonical hash 차이 가능).

| 항목 | 승인 검토 후보 |
|---|---|
| Provider / model | OpenAI / gpt-6.1-terra |
| Cases | L03-01 / L03-03, 합성 입력과 Mock 조회 결과만 |
| 모델 요청 | 사례 5회 / 전체 10회 |
| Mock Tool | 사례 20회 / 두 사례 최대 40회 |
| Timeout | 요청 30초 / 사례 120초 / 전체 240초; 남은 시간으로 축소 |
| Token | 요청 입력 200,000 / 출력 8,192; 별도 누적 token 설정 없음 |
| 예약 한도 | 사례 $1.30 / 전체 $3.00; Retry 0 |

입력 SHA256:
- L03-01: 7c46a2c69a807d29d4d655da70b4cba89adb57439c481320bde9fbc19975b3dd
- L03-03: 47f5ec4b60fa8f24e63e858ebcfcc177f0d8819e632297aeaae7f74e32a0dc48

2026-12-04 [공식 모델 문서](https://developers.openai.com/api/docs/models/gpt-6.1-terra)에서 Standard 입력 $1 / 출력 $5 per 1M tokens를 확인했다. 코드와 일치한다. 최대 요청 예약 $0.24096, 사례 5회 $1.20480, 전체 10회 $2.40960. 예약과 실제 usage 기반 추정은 구분되며 실패/Timeout 불확실 예약은 환급하지 않는다. 세금·가격 변경·서비스 과금 등에 대한 실제 청구 상한 보장은 아니다. 입력 제한은 long-context 할증 경계 272K 미만이다.

Provider Schema는 변환된 Structured Output과 Tool Calling을 사용하고 원본 Producer Schema 및 business validation을 보존한다. 공급자 실제 API 수락은 NOT_TESTED다. 모델/결제 확인은 사용자가 OpenAI Platform에서 올바른 organization/project의 Models/limits 및 Billing을 직접 확인한다. 인증된 API 조회는 수행하지 않았다. 키는 로컬 환경에서만 설정하고 채팅·Git·Drive에 공유하지 않는다.

## Protected Storage (읽기 전용)

`%LOCALAPPDATA%\TEAM_HOPE\ProducerLiveSafety`는 존재하지 않는다. 존재하는 상위 경로에는 reparse point가 없었다. 대상 ACL/상속/사용자별 권한은 디렉터리 부재로 NOT_TESTED다. 폴더나 ACL을 변경하지 않았다. 실제 승인 및 원장은 저장소 밖 고정 로컬 경로에만 두며 Git/Drive 업로드 목록에서 제외한다.

운영자가 새 폴더를 준비할 경우 아래 절차를 검토하여 직접 실행한다. 이미 존재하면 중단하고 기존 승인/소진/원장을 보존한다.
```powershell
$safetyPath = Join-Path $env:LOCALAPPDATA 'TEAM_HOPE\ProducerLiveSafety'
if (Test-Path -LiteralPath $safetyPath) { throw 'Existing storage: inspect without modification' }
New-Item -ItemType Directory -Path $safetyPath -ErrorAction Stop | Out-Null
$safetySid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
icacls $safetyPath /inheritance:r
if ($LASTEXITCODE -ne 0) { throw 'ACL inheritance failed' }
icacls $safetyPath /grant:r "*${safetySid}:(OI)(CI)F" '*S-1-5-18:(OI)(CI)F' '*S-1-5-32-544:(OI)(CI)F'
if ($LASTEXITCODE -ne 0) { throw 'ACL grant failed' }
Get-Acl -LiteralPath $safetyPath | Format-List Owner,AreAccessRulesProtected,AccessToString
```
이 절차는 이번 작업에서 실행하지 않았다. 실행 후 재검증해야 하며 다른 Allow SID, junction/symlink 또는 저장 실패가 있으면 LIVE를 차단한다.

## 최종 승인 조건 / 실행 보류

보호 저장소 ACL 검증, 계정 모델/결제 확인, 위 scope와 가격·한도에 대한 새 사람 승인 및 만료시각/고유 실험 ID가 필요하다. 승인 소비는 첫 요청 전에 원자적으로 기록되며 재실험에는 새 승인이 필요하다. 승인·원장 손상, 범위 변경, 만료, 예산/횟수/시간 초과 또는 비 Mock Backend는 중단 조건이다.

별도 사람 승인 이후에만 사용할 명령(이번에는 실행 금지):
```powershell
.venv/Scripts/python.exe -B producer_live_experiment.py --mode live --provider openai --cases 1 3 --batch-seconds 240 --approval-file "$env:LOCALAPPDATA\TEAM_HOPE\ProducerLiveSafety\<operator-approved-file>.json"
```
결과는 자동 승인 대상이 아니며 기존 11항목 Human Evaluation Rubric으로 사람이 평가한다. 실제 모델 품질·계정 가용성·API 수락·Human Evaluation·Backend/RAG 통합은 미검증이다. Windows 보호 저장소 provisioning은 NOT_TESTED. 로컬 파일 잠금은 악성 관리자/다중 호스트 방어를 보장하지 않는다.
