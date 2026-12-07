# STEP02-B Negotiation Engine 구현 계획

목표: 설계 V0.2의 네 모듈을 기존 Foundation 위에서 독립 Offline 분석으로 구현한다.
근거: 사용자 STEP02-B 승인, 인계 설계 V0.2 3·5·7·8절 및 Scenario A~H, NEG-T01~T42.
기술: 기존 Python 3.12.10, jsonschema, rfc8785, unittest. 추가 설치 없음.

사전 확인: final_report.md 전체 읽음. Foundation 95/95 PASS(5.823초), JCS 19/19 PASS(0.005초).
이전 evidence/test_results.json은 덮어쓰지 않는다. Reference·Journal 실제 방어 시험도 재실행했다.
기존 저수준 API는 caller의 신뢰 설정을 요구하며 인증 기능이 아니다. 운영 anchor 없음 상태를 유지한다.

## 구현 판단과 경계

공식 계약: 7개 enum, SourceSpan 코드포인트 범위, 후보 불신, TypedValue, 6개 Impact dimension,
9개 Strategy kind, 실행 권한 false. 기존 Schema를 바꾸지 않는다.
Codex 구현 판단: 새로운 언어 모델 없이 제한된 한국어 문장 구조를 해석한다. 인식 못한 문장·복합 부정은
incomplete/REVIEW_REQUIRED로 남긴다. 단어 포함만으로 수락을 결정하지 않고 전체 절·조건·부정·혼합 의도를 검사한다.
분류 explicit_acceptance도 고객 승인 증거가 아니다. Human Review Gate는 STEP02-C에 남긴다.

Codex 구현 판단: camera count는 equipment/category + camera_count 내부 selector,
production scope는 other/category + production_scope selector로 표현한다. 새 enum/Backend ID를 만들지 않는다.
기준값은 최신 project.requirements 및 최신 estimate.scope의 명시 필드만 읽는다.
그 밖의 기존 계약 자료는 임의 추론하지 않고 기준값 부족으로 검토한다. scope 키 규약은
합성 Offline adapter 규약이며 Backend 공통 계약 확정이 아니다.

신규 진입점 analyze_offline은 synthetic_test_anchor를 명시적으로 받으며 운영 모드를 제공하지 않는다.
Foundation 검증 실패/검토 결과이면 네 모듈을 호출하지 않는다. 운영 승인·실행 권한과 분석 PASS는 분리한다.
Journal은 기존 모듈을 그대로 사용한 저장 호환성 시험만 수행하며 자동 Workflow/저장은 연결하지 않는다.

## 작업 순서

- [x] tests/test_engine.py: 7종, Scenario A~H 수치, 11항목, 혼합·부정·누락·변조·Injection·실패 gate 시험을 먼저 작성하고 RED 확인.
- [x] src/negotiator/change_analyzer.py: recognize_requests(body), analyze_changes(request,bundle) → assessments/complete/codes/blocked/recognized. 질문은 Strategy 책임.
  candidate 원문 구간·email/body hash·의미·현재 baseline pointer·before를 검증한다.
- [x] src/negotiator/classifier.py: classify_response(request,bundle,change_result) → Classification.
- [x] src/negotiator/impact_analyzer.py: analyze_impacts(assessments) → Impact 배열; verified만 소비.
- [x] src/negotiator/strategy_engine.py: propose_strategies(classification,assessments,impacts) → Strategy 배열·질문.
- [x] src/negotiator/negotiation_engine.py: Foundation gate + 네 모듈 + 기존 Output 검증, not_committed/handoff=null.
- [x] 전체 신규 시험 GREEN, Foundation/JCS 별도 회귀, 독립 읽기 검토 및 필요한 회귀 수정.
- [x] 별도 STEP02-B evidence, 기술·규칙·Scenario/QA 추적·개발일지·README·CHANGES·최종 보고서 작성.

검토 초점: 인용된 승인/부정/조건부 승인, 질문 속 숫자를 변경으로 오해, candidate 의미 위조,
숫자·단위·원문 누락, Foundation 실패 후 분석이 실행되는 경로. 각 항목을 실제 회귀 시험한다.
Staging/Commit 및 다른 Agent 호출 금지. 원문·기존 구현·기존 테스트 보존. STEP02-C 자동 진행 금지.
