# 12월 9일 예비발표 실행 가이드 — V2.7 준비

## V3.1 최신 실제 결과 — 18번 발표 인계

실제 핵심 흐름은 B08초안저장 → B12 POL-01/POL-02 → 내부요구사항변경 → 사람B29 planning → OptionA PlanVersion1저장 → 사람PlanReview → 사람B29 estimating → 실제견적4,912,600원 → BackendB18 passed → 실제데이터IntegrationVerification PASS → 사람B19/B20 approved까지 완료·재조회했다.

Approval `APR-58498eae90a5497ab43f51eef514670c`, Estimate `EST-4c86ef57811845148386cd5f47691321` Version1, Document `DOC-35aeb5273f3b467a8ef678f3b37bfb10`, Hash `c5716183958bf4a836c945d97c0fdca894a959f97f6c04e69e69cbf44275a2d2`. 현재 estimating/revision4, 문서draft, 별도승인record approved. B20은 문서/프로젝트상태를 자동변경하지 않는다.

발표는 같은 Version/Hash/Approval의 연결과 금액을 보여준다. 내부승인과 실제고객수락을 구분하며 실제 외부발송·계약·지급·청구0. 8010은 Reader preflight이므로 전체실행이8010에서 이뤄졌다고 말하지 않는다. 원본Native MockVerification과 별도 실제데이터검증경로를 구분한다. Negotiator/Finance는 후속handoff 및 기존offline 합성시험 범위이고 Frontend E2E·전체7-Agent live E2E는 미완료다.

18번 workspace 진입점 `18_PRELIMINARY_PRESENTATION/README.md`는 이 기존가이드를 재사용한다. 새슬라이드·중복보고서는 만들지 않았다. 아래 V2.7 내용은 당시 이력이며 현재 결과와 혼합하지 않는다.

## 5분 구성

1. **업무와 책임(30초):** AI는 초안·계획·검증 보조, Backend는 계산·상태·권한 검증, 사람은 Option/Review/전환/최종 승인을 맡는다.
2. **실제 저장 증거(60초):** PRJ-001의 최신 Reader 증거와 기존 B08 저장 문서를 보여준다. 초안 저장과 실제 발송을 구분한다. V2.6 기준 inquiry/revision1, 계획/견적/승인0은 과거 상태이며 발표 직전 최신 결과를 우선한다.
3. **RAG 복구(60초):** 기존 B12 503과 V2.7 실제 결과를 함께 보여준다. 성공하면 실제 Evidence·출처·정책 적용 한계를 설명하고, 실패하면 안전한 오류/원인·남은 조치를 그대로 보여준다. Reference를 RAG 성공 증거로 제시하지 않는다.
4. **검토에서 정지하는 흐름(90초):** 기존 offline Native/HTTP 합성 증거로 Communication→PM→Producer→사람 Review 경계를 설명한다. 저장된 합성 증거임을 화면에 표시한다. V2.6 /result 차단 코드 개선은 신규5/영향회귀9로 따로 설명한다. 실제 견적·Native Verification live 완료로 주장하지 않는다.
5. **남은 통합(60초):** Frontend Agent/Reference 연결 및 Business Executor의 실제 candidate/Review/B29 입력이 남았음을 명시한다. seven-Agent PR 상태는 root 최신 GitHub 결과를 사용한다. 발표용 UI MOCK 스크린은 실제 API 시연과 구분한다.

## 발표 시작 전 최소 점검

- 실제 Backend/Agent/Frontend 실행 여부는 각 health 및 올바른 모드와 함께 확인한다. 단순 포트 점유는 제품 실행 증거가 아니다.
- PRJ-001 상태/Revision과 문서 Hash를 표시하고 비밀값·토큰·.env 화면을 열지 않는다.
- 새로운 업무 쓰기/재검색을 발표 버튼에 연결하지 않는다. 이미 승인된 범위를 넘는 live 호출 대신 저장 결과를 명시해서 제시한다.
- offline 서비스 `integration.service:app`을 business라고 표시하지 않는다. 기존 합성 Fixture Replay는 실제 LLM 호출이 아니다.
- 실제 사람 결정이 없으면 Review accepted, Option A/B, B29 또는 B20을 시연 목적으로 생성하지 않는다.

## 결과 표현

| 보여줄 내용 | 허용 표현 |
|---|---|
| B08 실제 저장·재조회 | 실제 Backend에 초안을 저장하고 내용/Hash 보존을 확인했다. 발송하지 않았다 |
| B12 최신 응답 | 해당 증거의 HTTP status, 실제 Evidence 유무 및 한계만 설명 |
| 과거 Native/HTTP 합성 시험 | 저장된 합성 입력과 실제 검증 로직으로 검토 정지를 확인했다 |
| Frontend MOCK | UI 화면 초안이며 Agent/RAG live 연결은 미완료다 |
| 전체 통합 | 사람 승인·E2E·PR/인계 조건이 남아 REVIEW_REQUIRED다 |

새 테스트를 반복하거나 다른 집계(메서드/subtest/QA ID/HTTP 호출)를 더해서 PASS 합계를 만들지 않는다.

## V2.7 최종 RAG 결과
실제 B12 HTTP200, POL-02 유효 근거1개, 기존 PRJ-001/B08 보존. POL-01은 실제 응답에 없어 Candidate GO 아님. v27-recovery/b12-result.json과 NEXT_APPROVAL_BUNDLE.md를 사용한다. 설치·모델 로딩 PASS, 실제 Backend8000 실행. 이전 RAG503 화면은 과거 기록임을 표시한다.
