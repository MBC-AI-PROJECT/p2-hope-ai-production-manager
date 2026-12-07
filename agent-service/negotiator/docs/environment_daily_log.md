# Environment & Dependency Record / Daily Development Log

2026-12-04 KST · HOPE · 김형석 · HUMAN × CT × CODEX.

## 실제 환경

Negotiator 전용 `agent-service/.venv/Scripts/python.exe`를 `-B`로 실행했다.
Python 3.12.10, SQLite 3.49.1, jsonschema 4.25.1, rfc8785 0.1.4.
최종 설치 목록과 실행 시각·경로는 `../evidence/test_results.json`에 기록했다.
고정 버전 목록은 `../../requirements-negotiator-step02a.txt`다.
최종 pip check 출력은 `No broken requirements found.`이며 종료 코드 0이다.
이번 재개 작업에서 추가 설치·가상환경 재생성은 하지 않았다.

rfc8785는 기존 설치 배포물 LICENSE에서 Apache-2.0을 확인한 기록을 계승한다.
Requires-Python >=3.8, 신규 런타임 의존성 없음. dev/doc/test extras는 설치하지 않았다.
Python 3.12.10에서 기존 19개 검증을 다시 실행했다. 새 환경 재설치 재현은 NOT_TESTED다.

## 복구 경위와 출처

Sandbox 초기화 실패 자체를 이번 재개에서 재현하지 않았다. 16:34 KST 세 위치의
소유권 복구는 사용자 보고이며 Codex가 실행한 ACL 변경이 아니다.
STEP01-C의 실행 복구, STEP01-D 기본 Python Access denied, STEP01-E 제한적 실행,
STEP01-F 독립 venv 생성은 기존 보존 보고서와 대화 실행 증거를 계승한다.
이번에는 Python 실행·로컬 증거 저장에만 제한적 권한을 사용했다. Sandbox 비활성화,
PATH·ACL 변경, Python 재설치, 다른 Agent 패키지 설치는 없었다.

기존 STEP01-F 보고서의 최종 SHA-256은 다음으로 보존 확인했다.
`8eadc88f03e92f37b160c21a0894ecfd39e15ee9ab4df4f057c4466c582007fb`.
다른 Agent 환경 전체 파일의 바이트 비교는 NOT_TESTED다. 이전 METADATA/pyvenv.cfg
전후 검증은 보존된 사전 보고서에 있으며, 재개 작업에서 다른 Agent 변경 명령은 없었다.

## 재개 작업과 오류 해결

1. 인계 README와 원문·공식 JSON을 읽고 설계 V0.2 기반 구현 계획을 기록했다.
2. 기능별 누락/실패 테스트 후 Schema·Hash·Reference·Journal·Context를 구현했다.
3. jsonschema 선택적 날짜 검사 의존성이 없어 잘못된 날짜가 통과하는 문제를 명시적 검사로 보완했다.
4. RFC 숫자 예제의 유한 1E30을 과도하게 거부한 문제를 정상 float와 안전 정수 제약으로 분리했다.
5. Journal의 내부 후보와 외부 확정 Output 검증 경계를 분리하고 정확한 재시도 복구를 추가했다.
6. 독립 검토에서 미래 시각·근거 오연결·승인 담당자 변조·순환 Handoff·저장 결과 변조를 재현했다.
   해당 실패를 회귀 테스트로 남기고 차단하도록 수정했다.
7. Context 수정 중 message 분기에서 observation을 참조하여 전체 실행 27 ERROR가 발생했다.
   관측 전용 검사를 absence 분기로 이동한 뒤 전체 93 PASS, 추가 계약 시험 후 최종 95 PASS를 확인했다.
8. 최종 감사 대조에서 MASTER V0.3 기준 문자열이 65자리임을 발견했다. 전사 오류로 단정하거나
   원문을 고치지 않고 REVIEW_REQUIRED로 기록했다. JSON 4개와 MASTER V0.4 로컬 Hash는 일치한다.

PowerShell 파이프의 한글 문자열 비교와 Hash 고정 길이 검색 실패가 있었으며,
영어 식별자와 길이 제한 없는 원문 추출로 원인을 확인했다. 이는 원문 변경 작업이 아니다.
상세 RED/GREEN 이력은 각 모듈 문서, 최종 실제 실행 목록은 evidence에 있다.

## AI 제안과 사람 결정

사용자가 승인한 것은 STEP02-A 기반 구현·테스트·문서 작성이다. AI는 계약 관계 검사와
안전한 실패·재현 테스트를 구현했다. 운영 TrustAnchor 승인, MASTER Hash 정정,
복수 페이지 수집 계약, STEP02-B 시작 결정은 사람/CT에게 남겨 두었다.
Live LLM·유료 API·Agent 호출·고객 승인·가격 확정은 수행하지 않았다.

Google Drive 공식 문서 저장, GitHub Commit 링크, 팀 검토·독립 재현은 NOT_TESTED다.
로컬 구현·검증 기록이 존재하지만 프로젝트 전체 Definition of Done 충족을 주장하지 않는다.
