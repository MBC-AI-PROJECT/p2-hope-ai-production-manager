# 12월 9일 예비발표 실행 가이드 — V2.7 준비

## V3.2 current baseline / 2026-12-08

- Published authorized 15-file commit: `f4f1d1108175e0438605cd47476539c2efd5c86f`, branch `feature/ai-multi-agent-integration`. User PowerShell Push completed; independent GitHub branch-ref query confirms Local/Remote SHA MATCH. Older unpublished/8bfb76d notes below are historical.
- Actual human B20 approval, Estimate Version 1 / content hash / KRW 4,912,600 remain preserved. No actual customer acceptance, contract, payment, invoice or email delivery.
- New local `integration/final_readonly_flow.py` reuses existing PM dispatch/state methods for Verification -> Negotiator -> Finance read-only handoffs. Input is a previously fetched actual snapshot, not fresh HTTP business execution. Communication/Producer/Estimator reuse historical actual receipts.
- Three focused methods PASS: normal handoff, stale approval binding block, timeout stop. Result REVIEW_REQUIRED / PM waiting_review / business_api_calls=0. No additional whole-Test-ID PASS counted against the existing 88 designs.
- 8010 remains Reader Preflight. Full PM live Executor, Negotiator/Finance Backend workflows and seven-agent live E2E remain incomplete. Frontend actual connection evidence will be reported separately.
- V3.2 PM/Frontend changes and this documentation supplement are local after f4f1d11, NOT included in that published commit.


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

## V3.2 official Drive delivery targets (prepared; NOT uploaded)

Use the existing README, CHANGES, integration report and Frontend handover as the document set. Verify the following synthetic-project evidence hashes after upload; do not upload .env, tokens, model cache, venv, logs containing secrets or unrelated customer data. Actual Drive folder/file IDs and remote hash verification remain pending.

| Evidence | SHA-256 |
|---|---|
| docs/multi-agent-integration/evidence/v30-verification/actual-verification-input.json | `6c6a8bed783d08baeee6489afba8b085767f736af66c3824493dad111a2957b2` |
| docs/multi-agent-integration/evidence/v30-verification/actual-verification-result.json | `9719b8b3950ffb1dbac3f1487751ade88ba25f4242268fd0ea2c6f736042ba56` |
| docs/multi-agent-integration/evidence/v31-handoff/approved-handoff.json | `6d6c2eaf720d6c9337a7de23d9622f8c815ed35c71b2eceacb150ab9c27395ee` |
| docs/multi-agent-integration/evidence/v31-handoff/negotiator-result.json | `52360519cf3c650184d32a72b3c1631c7d08e7888697ac5bbda48bab250bda34` |
| docs/multi-agent-integration/evidence/v31-handoff/finance-focused-results.json | `45ea2764895473653c6e4b473b1c1a7a6aa35fb30e7b7dc3f60cc7a538ea3db2` |
| docs/multi-agent-integration/evidence/v32-flow/readonly-flow-result.json | `914be33eb1238489dd0695c0878d50665de895917c6df969fed7149353ad4275` |

### V3.2 Frontend actual HTTP evidence

Approved lock-only npm ci completed (180 packages); build PASS, no lock version changes. Existing frontend now exposes `/agent-log/reader-preflight`. Actual 5173 -> 8010 / 8000: B04 200, G01 202, G02 200, result 200, B17 200. Run `run_a133580cef45461c9817f055885bbe76` is process-local Reader preflight, not a business execution run. G02 status is `failed` with `WORKFLOW_REVIEW_REQUIRED`; result is a review boundary, NOT completed business work.

B17 uses the document-version resource `DOC-35aeb5273f3b467a8ef678f3b37bfb10`, not the EST logical target. An initial EST-path 404 was corrected against the existing Backend adapter contract. Actual amount/version/hash match the preserved approved estimate. PRJ-001 remains estimating/revision4. Secrets stay server-process-only; new business writes=0.

HTTP evidence: `docs/multi-agent-integration/evidence/v32-frontend/live-http-results.json`. Browser click/screenshot E2E is pending: browser host unavailable and unrelated existing Chrome window access rejected by automatic approval review. Requested a dedicated local Frontend window. Full Frontend E2E is NOT_TESTED. These frontend source changes remain local/unpublished after f4f1d11.

## V3.2 final readonly service connection ? 2026-12-08

Current 8010 explicitly selects `integration.service_final_readonly:from_env`; the original B04 Reader factory remains available unchanged. Current 5173 selects `P2_PREFLIGHT_SCOPE_MODE=final_readonly`. New scope is `PRJ-001-FINAL-READONLY-DIAGNOSTIC-NO-BUSINESS-EXECUTION`; input mode is `FRESH-GET-BASELINE-CHECK-THEN-LOCAL-SNAPSHOT-REPLAY`. No automatic fallback or full business execution claim.

Actual TCP diagnostic and actual Backend B04/B17/B21/B16 GETs PASS: latest project/estimate/approval match the preserved baseline and estimate list. Existing PM dispatches local Verification, Negotiator and Finance handoff functions, returning REVIEW_REQUIRED. Historical Communication/Producer/Estimator receipts and Plan/policy/B18 evidence are reused, not freshly executed. Sequential reads are not an atomic snapshot.

Actual 5173 -> 8010/8000 run `run_1d3d324173814f64bfd06406ac92aa86`: B04 200, G01 202, G02 200, result 200, B17 200. Project estimating/revision4, Estimate Version1/hash unchanged, total KRW4,912,600. Existing B20 record matches. Facade human_approval=false means this execution grants no approval; it does not negate the stored approved B20. Backend writes=0, paid calls=0, tokens persisted=false.

New scoped tests: service factory 4 methods PASS (in-process transport, separate from real HTTP evidence); Frontend display 3 checks PASS; explicit mode 9 assertions PASS; final-mode build PASS. Do not add these counts to the original 88 whole cases or repeat prior suites. G02 failed/human_review_boundary and allowed error codes are now displayed with request/observed revision and bound document tuple. Browser click/render E2E remains NOT_TESTED pending the dedicated local window; no screenshot evidence is claimed.

Evidence: `evidence/v32-flow/live-service-result.json`, `paired-final-http-results.json`; `evidence/v32-frontend/display-check-results.json`, `mode-check-results.json`, `build-final-mode.log`. These changes are local after published f4f1d11, with no additional Stage/Commit/Push. Full seven-agent live business E2E, durable Run/Event, original Negotiator/Finance live business adapters and actual customer/financial stages remain incomplete.


## V3.4 병렬 마감 보충 — 2026-12-08

[최신 발표 인계](../v34-closing/presentation/V34_PRESENTATION_HANDOVER.md)가 최신 범위다. 이전 미연결·미게시 기록은 당시 관측으로 보존한다.
기존 실제 HTTP 및 전용 브라우저 부분 통과 결과를 유지하고, 견적4,912,600원/draft와 B21 조회 내부승인approved를 구분했다. Reader Preflight 제목 오류는 Header 매핑 누락이다. 현재8010 공개응답에는 단계별 Handoff가 없으며 후보패치는 미반영이다.
사용자 확인에 따라 Frontend 강신영님 협의 전에는 전달용 최소패치만 준비했다. Agent 후보는 기존 응답·run격리·owner검사·승인표시·allowlist·타입경계를 메모리 직렬화6그룹으로 추가 검증했다. 기존 시험/전체88QA 재실행·PASS수 합산0, 실제PM flow/새업무HTTP/서비스재시작0.
17번 최신QA·18번 발표 인계를 갱신하고 Git게시 allowlist와 상세Commit Message를 준비했다. Stage/Commit/Push0, BackendV0.15·DB·기존제품파일·원본6캡처 보존. 최신MainV0.16은 정적계약확인만이며 Backend담당245PASS/격리복원은 별도환경보고다. Analytics비활성 유지. 수정후집중브라우저E2E·최종캡처와 실제공개Handoff는 대기한다. 15:00 FREEZE 후 미반영 항목은 이월한다.


## V3.5 최종 마감 — 2026-12-08

사용자가 Frontend 강신영님 협의 완료를 확인한 뒤 준비된 Frontend4개·Agent Projection2개 파일만 반영했다. Header제목, B21기존B20승인 표시, 현재run Handoff표시의 집중 브라우저E2E를 통과했다. `npm.cmd run build` exit0 및 적용factory→result직렬화 집중검증PASS. 기존전체QA를 반복하지 않았다.

실제 화면: Reader Preflight / INTEGRATION DEMO, 견적4,912,600원·문서draft, 내부Approval approved, PM integration_fixture → Verification PASS → Negotiator PREPARED_READ_ONLY → Finance CANDIDATE_ONLY. 12:59 KST 동일run GET재조회와 B04/B17/B21 기록은 화면 및 기존 저장기준과 일치한다. 이전 'Handoff 미제공/패치 미반영' 문구는 V3.4 당시 이력이며 현재 최종결과로 대체해 해석한다.

Backend8000 PID33228 유지, 로컬8010/5173만 패치반영 재시작. 업무쓰기·B20재실행0, 기존캡처6장hash불변, 추가보안캡처4장확보. 원본비보안임시캡처삭제. Agent재시작 전process-local run은 저장증거로 보존했으며 현재run과 혼용하지 않는다.

전체7-Agent Live업무E2E는 REVIEW_REQUIRED 유지. 과거계획·정책·B18재사용, 고객수락·계약·지급·청구 미완료, 영속Run/Event 및 Native후속live미연결. BackendV0.15유지, Analytics비활성. 정적V0.16호환성과 별도환경245PASS를 현환경실행결과로 합산하지 않는다.

코드변경은종료하고 검증source hash와 캡처로15:00DEVELOPMENT FREEZE대상을고정한다. 최종Stage·Commit·Push는별도일괄승인대기이며 실제Git쓰기0. 공식Drive저장대상·GitHub기준링크를 정리했으나 신규Drive업로드·최종원격게시완료는아니다.
