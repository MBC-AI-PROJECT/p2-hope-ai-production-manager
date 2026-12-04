# STEP13 CT PowerShell 실행 절차 검토

2026-12-04 · 검토만 수행 · 실제 실행 전

종합 **REVIEW_REQUIRED**. 사람 LIVE 승인은 확인했으나 Key 만료일 및 공급자 측 월간 지출 한도 최종 적용값은 NOT_VERIFIED다. 확인 전 실행하지 않는다. 공급자 한도 존재·설정·강제 적용 여부는 운영자가 확인하며 로컬 $3 예약 한도와 동일시하지 않는다.

| 항목 | 결과 |
|---|---|
| 기존 CLI 인수/experiment+cases JSON 구조 | PASS |
| local/remote HEAD, 체크포인트28개 해시, scope | PASS |
| prepare false 및 요청/token/예약/timeout 제한 | PASS |
| 실제 보호 저장소·ACL / Mock-only 강제 | PASS |
| prepare UUIDv4 / UTC 절대 만료15분 | PASS; 수정 절차에서 UUIDv4 형식도 명시 검사 |
| CT launchGuard CreateNew + Flush(true) | PASS: 프로세스 간 원자적 1회 차단; 실패 후에도 보존 |
| CT 승인 파일 Test-Path 후 WriteAllText | FAIL: 원자적 신규 생성 아님; CreateNew+Flush(true)로 보완 |
| CT stdout/stderr PowerShell 리디렉션 | REVIEW_REQUIRED: 5.1은 UTF16 출력 가능; 명시 UTF8 자식 pipe 및 파일 저장으로 보완 |
| CT 예외/중단 후 execution.json | FAIL: 정상 반환 후만 기록; finally로 보완 |
| 수정본 PowerShell5.1 문법 | PASS: 실제 AST Parser 5.1.26100.9818, 실행하지 않음 |
| PowerShell7 실제 실행 | NOT_TESTED |
| 사용자 Key 만료/공급자 지출 한도 | NOT_VERIFIED — 실행 전 확인 필요 |
| LIVE/API 수락/모델 품질 | NOT_TESTED |

수정 파일: STEP13_OPERATOR_EXECUTION_REVIEWED.ps1. 제품 코드 수정 없음. 수정본은 운영자 전용이며 Codex에서 실행하지 않았다. 승인 JSON, launchGuard 및 LIVE 요청을 생성하지 않았다. AST 파싱은 스크립트 실행이 아니다.

실행은 기존 키가 등록된 PowerShell에서 파일 내용을 검토한 뒤 한 번만 한다:
```powershell
& '.\STEP13_OPERATOR_EXECUTION_REVIEWED.ps1'
```
위 상대경로는 agent-service 기준이다. ExecutionPolicy에 막히면 임의 우회하거나 여러 번 재시도하지 말고 오류를 보고한다. 스크립트 시작 확인은 키 만료·공급자 지출 설정 검토 확인이며 추가 LIVE 승인 발급이 아니다.

보완 사항: native Git exit code 확인, 원자적 승인파일 생성, UUIDv4 확인, 동일 expiry/operator_reference, UTF8 BOM 없는 승인/결과, 별도 stdout/stderr 비동기 읽기로 pipe 교착 방지, 예외 시 가능한 실행기록 보존, finally 키 제거, 남은 자식 프로세스 중단. guard 이후 실패하면 새 ID 재발급도 금지한다.

제한: OS 강제 종료/전원 차단에서는 finally·출력 저장을 보장하지 않는다. 취소 시 stdout/stderr가 완전하지 않을 수 있으며 영구 예약은 보존하고 실제 청구 불확실성을 인정한다. launchGuard는 단일 로컬 파일시스템의 실수/동시 실행 방지이며 악성 사용자에 의한 삭제 방어가 아니다. 제품 scope에는9개 코드/정책 해시만 직접 포함되지만 이번 검토는 Git tracked 무변경과 체크포인트28개 raw hash도 확인했다. 실행 직전 Git tracked 무변경을 다시 검사한다.

exit0은 CLI가 REVIEW_REQUIRED를 반환했다는 뜻일 수 있다. 각 records의 case_id, status, error, provider_requests와 usage를 분석해야 한다. 한 사례에서 실패하면 이후 사례는 미실행일 수 있다. raw Provider 오류/응답 전문은 기존 CLI가 보존하지 않을 수 있어 없는 값은 NOT_RECORDED로 표시한다. 실행 결과 수신 전 모델 품질·사람평가 점수는 작성하지 않는다.

사용자는 실제 실행 후 결과 디렉터리의 stdout.json/stderr.txt/execution.json 경로만 전달한다. 실제 승인파일·consumed·ledger·launchGuard·키는 공유하지 않는다. Codex는 결과 파일만 별도 범위로 읽고 민감정보를 제거한 증거를 공식 Drive에 인계한다.
