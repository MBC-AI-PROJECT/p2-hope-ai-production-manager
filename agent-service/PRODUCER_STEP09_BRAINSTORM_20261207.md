# BRAINSTORM 전달문 — Producer Offline Demo 준비

2026-12-07 · 김형석 · DAY05 STEP09 · 전달용 문안 / 발송 없음

Producer 단독 Offline 정상 Demo와 인계 자료를 준비했다. 기존 P01 Fixture를 재사용하고 Runtime·원본 Schema·API를 변경하지 않았다. 최종 run-02에서8개 Runtime 정상/중단/오류 실행과1개 과거 LIVE 실패 표시 검증, 총9/9 기대 동작 확인. V0.14 후보 형식8/8 PASS. 기존251/77/7/14 기록과 합산하지 않는다.

정상 P01: MOCK-PRD-P01-NORMAL revision1, MOCK-SNAPSHOT-P01-NORMAL, Option A 단일카메라 / B 2카메라, 4K3분1편, 촬영12/06–07, 후반12/08–10, 검토12/11, 납품12/12. 날짜는 고정 합성 시나리오다. Fake3턴·Mock15회·실제LLM0. 사람용 계획, 원본Input/Output, SavePlan Preview, 인계후보, Frontend표시자료와 Run이벤트후보를 보존했다.

**GO≠승인.** Native 정책pending_review, can_submit_estimate=false, REVIEW_REQUIRED 유지. Backend/Estimator 문서상 native Preview의 긍정승인·견적 활성화는 미합의다. plan_version_id/review_id는null. PM의 Estimator 배정과 실제저장은0이다. End-to-end 성공으로 발표하지 않는다.

V0.3 TIME_LIMIT / V0.4 RUNTIME_MODEL_TIMEOUT / V0.4.1 MODEL_RESPONSE_OR_TRANSPORT_ERROR로 세 번 모두 최종계획 미확보. 정상Demo와 LIVE실패를 명시적으로 분리하고 추가LIVE나 자동fallback을 하지 않는다.

공동 협의: PM은 B35~B39 영속Run과 memory checkpoint/terminal 이후 이벤트를 조정, Estimator는 native 정책 차단 및 Context매핑, Communication은 분석결과와 Producer brief/source 연결을 확인한다. Backend는 합성ID·진단저장·영수증·Run 소유권/sequence, Frontend는 출처/검토필요/미저장 표시와 실패화면을 재현한다. 현재 FE 조회시연 PRJ-001을 P01 Mock ID와 혼합하지 않는다.

발표 설명: “정상 화면은 합성Fixture와 실제 Producer 검증로직의 Offline Demo입니다. LIVE는 최종계획 미확보였으며, 사람이 검토하고 Backend 정책을 충족하기 전에는 견적으로 진행하지 않습니다.”

자료: P2_AI_Producer_Offline_Demo_Handover_김형석_20261207_v0.1.md, PRODUCER_STEP09_PLAN_PREVIEW_20261207.md, PRODUCER_OFFLINE_DEMO_HANDOVER_20261207.zip. 공식Drive 검증은 STEP09 receipt 참조. 팀원 재현·API공동승인·DB/Frontend/PM/Estimator 실제통합은 NOT_TESTED/REVIEW_REQUIRED. 이번 범위 종료 후 중단.
