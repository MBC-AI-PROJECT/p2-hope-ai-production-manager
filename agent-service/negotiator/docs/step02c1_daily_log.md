# 2026-12-07 개발일지 — STEP 02-C.1

HOPE · 김형석 · HUMAN × CT × CODEX · AI-05. 실행 모델: Codex; 제품 Live LLM 호출 없음.

## 재개 검증(개발 전)

앞선 사용자 승인 체크포인트: 95+32+19=146 PASS, FAIL/ERROR/SKIP=0,
94개 파일 전후 Hash 동일, 인계 receipt 9/9, Python 3.12.10 및 pip check PASS.
HEAD 290525d572d3b1d772cf35f416984629aa52fec4, feature/ai-negotiator-agent.
미추적 80개, staged/tracked diff 없음. 이 결과를 이번 신규 테스트 수에 더하지 않는다.

## 근거와 구현 판단

- 사용자 2026-12-07 STEP02-C.1 지시로 내부 계약 보완·구현·시험·로컬 문서화를 승인받았다.
- 공식 개발일지 Google Docs를 수업 계정으로 읽고 CT 제안 11절의 operation 분리·append-only·projection을 확인했다.
  과거 문서가 스스로 명시한 로컬 검증 한계와 제안 상태는 유지한다. Drive 쓰기는 수행하지 않는다.
- 기존 V0.2 ReviewBinding/HumanReviewRecord와 review_matches, Journal 저장 경로 및 preflight를 대조했다.
- `writing-plans`/`executing-plans`/TDD의 문서·시험 순서를 적용한다. 사용자의 금지에 따라
  Commit 및 worktree 생성·이동·정리 명령은 실행하지 않는다. 계획과 결정 이력은 이 디렉터리에 유지한다.
- 판단: ReviewJournal 하위 클래스로 추가하고 기존 Journal.commit의 검증·멱등성은 유지한다.
  비용: legacy commit만 사용하는 호출자는 새 Review 경로로 명시적으로 전환해야 한다.
- 판단: 최신성은 합성 프로젝트 snapshot CAS와 시간/Revision 비역행으로 한정한다.
  외부 최신성 인증은 구현하지 않는다. 동시 snapshot의 순서가 불명확하면 REVIEW_REQUIRED로 중단한다.
- 판단: 합성 Review 전체 hash의 별도 allowlist를 추가했다. origin 문자열만으로 자기 발급한
  accepted를 받아들이지 않는다. 실제 인증을 대체하지 않으며 호출자 설정은 신뢰 경계다.
- 판단: 새 API는 Handoff를 생성하지 않는다. 기존 Handoff 보존만 검증하고 Builder 통합은 NOT_TESTED다.

## 실제 개발 실행 이력

1. Addendum 및 R01~R18/S01~S08 26개 테스트 작성.
2. 구현 전 실행: 26 FAIL, 0 ERROR. review_journal 모듈 미구현 assertion으로 RED 확인.
3. ReviewBinding 투영·ReviewJournal·원자적 migration·기존 Journal transaction hook 구현.
4. 첫 구현 실행: 기능 assertion 통과, cleanup ERROR 3건(R15/R18/S07).
   원인: sqlite3 connection context manager는 transaction만 종료하고 연결 자체는 닫지 않는다.
   테스트를 contextlib.closing으로 수정. 기존 테스트 기대값 변경 없음.
5. 재실행: 26 tests PASS, 0 FAIL/ERROR/SKIP, 종료 코드 0.

## 진행 상태

6. S09~S15 추가: migration rollback, commit 전 프로세스 종료, 새 Review ID, 분석 CAS 경쟁,
   저장 변조, 최초 Review 충돌, 반대 순서 Context/Review 경쟁. 신규 33 PASS.
7. executing-plans의 독립 검토 요구에 따라 읽기 전용 리뷰 agent 1개를 사용했다.
   리뷰어는 파일·Git을 수정하지 않았다. 운영 인증·DB 전체 장악·Backend·Builder·배포는 범위 밖으로 명시했다.
8. Important 4종(구버전 writer/포인터 역행, commit 후 응답 표시, RFC3339 정밀도,
   REPLACE append-only 우회)을 S16~S22로 실제 재현했다. 앞 6건 FAIL 및 REPLACE 1건 FAIL을 확인했다.
9. SQL 관찰 trigger와 append-only 분석 순서, acknowledgement_unknown 응답,
   대소문자 정규화·Decimal 소수초 비교, identity 충돌 INSERT trigger로 수정했다.
   신규 40건 PASS, 0 FAIL/ERROR/SKIP. 기존 회귀 기대값은 그대로다.
10. Minor 문서 불일치(진단 도구에도 fixture 생성 함수 존재)를 Addendum에서 바로잡았다.
11. 신규 전체 결과 기록기의 sqlite3.sqlite_version을 함수로 호출한 오류가 증거 저장 직전에 발생했다.
    문자열 속성 참조로 수정 후 전체 기록 명령을 재실행한다. 실패 실행을 PASS 증거로 간주하지 않는다.

전체 회귀·증거·문서 최종 확인 결과는 최종 보고서와 신규 evidence에 기록한다.
중간 PASS를 STEP02-C 전체 또는 운영 완료로 표시하지 않는다.

## 최종 실제 결과

Foundation 95, Engine 32, JCS 19, Review 40: 총 186 PASS, FAIL/ERROR/SKIP=0.
전체 discovery 167 PASS 별도 재실행, pip check 종료 코드 0. 최종 runner 종료 코드 0.
evidence/step02c1_results_20261207.json 신규 저장 확인.
추가 재현 첫 실행에서 다른 Review에 같은 key를 써 B가 충돌했다. 기존 증거는 보존하고
v2 재현에서 NEG_REVIEW_IDEMPOTENCY_CONFLICT를 assert한 뒤 새 key의 B 성공을 검증했다.
A/B 모두 committed→accepted_for_analysis, 과거 Analysis 재시도 후 최신 AN1-2 유지.
이 실행 오류와 키 충돌을 제품 결함 수정이나 추가 테스트 PASS 건수로 계산하지 않는다.
README 2개·CHANGES와 Addendum·기술 설계·migration·QA·최종 보고서를 갱신했다.
공식 Drive 쓰기 및 Git 작업 없이 사용자·CT 검토 대기로 중단한다.
