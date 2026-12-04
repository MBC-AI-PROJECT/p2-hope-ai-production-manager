# Producer First LIVE Experiment — Preflight / 실행 대기

2026-12-04 · TEAM HOPE · 운영자 김형석

상태: PREFLIGHT_PASS_OPERATOR_EXECUTION_PENDING. STEP13 사람 승인 메시지는 확인했으나 실제 실행 결과는 아직 제공되지 않았다. Codex는 별도 LIVE 실행, API Key 조회/복사, 실제 승인 파일 발급을 수행하지 않았다.

## 최종 읽기 전용 확인

- Branch feature/ai-producer-agent, local 및 실제 GitHub remote SHA 모두 31d6b3bf123f89476e3b32bdc371d3db937701ae.
- 체크포인트 28개 raw SHA256 일치. 추적 코드 및 Stage 변경 없음.
- Producer .venv Python 3.12.10. jsonschema4.25.1 / referencing0.37.0 / httpx2 2.17.0.
- 실제 prepare 함수 실행 결과 approved=false. 전체 scope_hash 542b846f554b27a3394077533ca626a96797164f99746e7b290cde21dd7a57c2 일치. 입력·Mock Backend·코드 hash는 PRODUCER_STEP13_PREFLIGHT_20261204.json에 보존.
- 보호 저장소 PRIVATE_STORAGE_PASS. STEP11 생성 및 검증 이력을 확인하고 현재 ACL 재조회: 상속 차단, 현재 사용자/SYSTEM/Administrators만 FullControl. 공유 문서에는 개인 SID와 컴퓨터 이름을 기재하지 않는다.
- HTTPTransport는 gate 검사 후에만 환경변수 키를 읽고 고정 Responses endpoint로 전송한다. trust_env=false, redirect=false, 자동 retry 없음. ProducerPreparedRuntime은 exact ProducerMockTools type을 강제한다. 이번에는 HTTPTransport.send를 호출하지 않았다.
- 2026-12-04 공식 가격: Standard 입력 $1 / 출력 $5 per1M tokens. https://developers.openai.com/api/docs/models/gpt-6.1-terra

## 승인 범위와 대기 조건

OpenAI gpt-6.1-terra, L03-01/L03-03, MOCK ONLY. 모델 사례당5/전체10, Mock Tool 사례당20. Timeout 요청30/사례120/Batch240초. 요청 token 입력200000/출력8192. Retry0. 예약 사례USD1.30/전체USD3.00. 로컬 예약은 실제 청구 한도를 보장하지 않으며 사용자가 이를 승인했다.

사용자 보고: Project P2-AI-PRODUCTION-MANAGER, creditUSD4.97, auto-reloadOFF, Standard, 모델허용, 키권한 List models Read/Responses Write. 독립 인증 조회는 하지 않았으며 API 수락은 NOT_TESTED. Key 만료 및 공급자 측 지출 한도 최종 확인은 아직 사용자 회신 대기다.

CT의 PowerShell 절차는 아직 제공되지 않아 검토 PENDING. 절차를 받으면 prepare 반환값의 experiment_binding/bindings 사용, 새 UUIDv4, 동일한 timezone 포함 절대 만료(발급+15분 이내), operator_reference, 보호 경로 내 exclusive 파일 생성, 중복 실행 금지, UTF8 JSON, exit code 및 결과 보존을 확인한다. 키·실제 승인 파일 내용은 요청하지 않는다.

## 사용자 실행 후 분석 계획

사용자가 키가 설정된 동일 PowerShell에서 단 한 번 실행한다. Codex는 별도 프로세스에 키를 가져오거나 중복 승인을 발급하지 않는다. 실패 시 자동 재실험/모델전환/승인·원장 초기화 금지.

원본 stdout JSON, stderr, exit code, 시작·종료시각과 경과시간을 별도 로컬 결과 경로에 보존한다. 공유 전 키·승인·원장·개인정보가 없는지 확인한다. 기존 CLI는 원시 Provider 응답 전문/HTTP 오류 본문을 보존하지 않을 수 있으므로 결과에 없는 정보는 NOT_RECORDED로 표시하고 추정하지 않는다.

각 사례별 실행 여부, Runtime status, provider_requests, tool_calls/audit/counts, usage input/output/reasoning tokens, reserved와estimatedUSD, elapsed/error, Output Schema 검증, 제작범위·콘셉트·인력·장비·촬영/후반·근거/단가ID·위험·SavePlan Preview를 분석한다. 미실행 사례는 NOT_EXECUTED. 실제 OpenAI Billing은 운영자 확인값과 로컬 usage 추정을 분리한다.

Human Evaluation은 기존 producer_live_evaluation/HUMAN_RUBRIC_20261204.md 11항목 그대로 유지한다. 모든 사람 점수는 미평가이며 임의 생성하지 않는다. 실제 SavePlan 저장·B29/B14·사람검토 생성·고객발송·견적제출은 금지한다.

## 개발일지 / BRAINSTORM 전달

STEP13 최종 비유료 Preflight 통과. 기존 코드와 210개 테스트 증거를 보존하고 테스트를 반복하지 않았다. 실제 유료 요청0, 승인파일발급0, 키조회0. 사용자 승인 범위 내 단일 실행을 위한 CT 절차 검토 및 사용자 최종 확인을 기다린다. 실행 결과 수신 전 실험 성공/실패 또는 모델 품질을 주장하지 않는다. 공식 Drive에는 현재 단계의 비민감 문서·Preflight만 저장하며 실제 승인/영구 원장은 공유하지 않는다.
