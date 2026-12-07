# Finance 인계 계약

상태: Finance 내부 제안 계약 V0.2. 상대 Agent·Frontend·Backend 공동 수신 계약으로 승인된 상태가 아니다. 실제 통합은 NOT_TESTED다.

입력은 `schemas/input.json`, 출력은 `schemas/output.json`이다. Runtime의 Principal은 trusted application composition에서 주입한다. 입력 requested_by/purpose는 권한 부여 근거가 아니다. 외부 시스템에서 사용할 인증 방식·scope resolver는 아직 없다.

| 수신자 | 전달 내용 | 수신자에게 필요한 작업 |
|---|---|---|
| PM Orchestrator | pm_handoff, diagnostic/run 상태, financial_snapshot, blockers, function_results | 과거 Receipt와 현재 검토 구분, 사람 검토 routing, 실제 전이는 별도 승인 |
| Verification | verification_handoff의 최신 문서 tuple·evidence·epoch | 독립 검증 후 동일 tuple에 묶인 validation evidence 회신 |
| Human reviewer/Frontend | human_review_candidate, frontend_summary | simulation 표시 유지, 미확인=null, 승인 후보와 실제 승인 구분 |
| Backend 담당 | OpenAPI 원본/ID 경계/오류 참조 | Snapshot 비교 근거·운영 TrustAnchor·원자 읽기 계약 공동 결정 |

Handoff 공통 필드는 handoff_id/run_id/business_key/project_id/contract_id/kind/status/document_reference/evidence_refs/blockers/recommended_action/observed_revision/read_epoch/facts/unknowns/blocked_work다. status는 항상 CANDIDATE_ONLY다. PM 후보의 상세 금액은 같은 FinanceOutput의 financial_snapshot으로 연결한다. Frontend는 `frontend_summary`와 최상위 blockers/evidence_ids를 함께 소비한다.

Verification mapping은 `handoff.verification_request`에서 `/api/v1/documents/{document_version_id}/validations` 및 `{expected_target_version, content_hash}`로 만든다. 실행 함수가 아니며 executed=false다. B18/B19/B20 호출은 0이다. approval_reference는 B21에서 읽은 기존 합성 승인 근거이며 Finance가 만든 승인 기록이 아니다.

새 문서 버전의 검증 결과가 없거나 failed이면 HUMAN_EVIDENCE_REVIEW만 만든다. passed이고 미해결 문제가 없으면 HUMAN_APPROVAL_REVIEW 후보다. 같은 target_id라도 ID·version·hash·validation이 다르면 과거 승인을 거부한다. Principal 자신이 승인자인 경우 human registry에 포함돼 있어도 차단한다.

Receipt 재전달은 과거 결과만 반환하고 모든 신규 handoff 후보는 null이다. 원래 Idempotency Key와 요청 tuple을 보존한다. Timeout 뒤 자동 재호출을 제안하지 않는다. 재시작 후 무증거 Mutation은 차단한다.

## 통합 전 공동 결정

- trusted principal/운영 actor registry와 evidence resolver, 실제 client acceptance 출처.
- current Snapshot 비교 API·해시 계약 및 여러 GET의 원자 읽기 보장.
- 승인·배분·미해결 고객조건 원장과 오류 처리 책임.
- B35~B39의 외부 run ID, local run ID, parent/child·재시도·output_refs mapping.
- 영속 Journal/Receipt 복구·보존 정책과 프로세스 간 중복 제어.
- 문서 tuple·Schema 버전과 후보 수신 acknowledgment/중복 처리.

실제 HTTP/DB Adapter 추가는 이번 범위가 아니다. 다른 Agent 코드나 공통 API는 변경하지 않았다.

## 최종 Entry Point 및 재현

Python Entry Point는 `FinanceRuntime(adapter, principal).run(request)`다. import는 finance.workflow_engine, finance.mock_adapter, finance.permission_gate를 사용한다. 합성 CLI는 agent-service에서 Finance venv로 `-E -s -B -m finance --scenario draft`를 실행한다. 팀원 전체 재현 명령은 FINAL_QA_REPORT에 있다.

Input/Output 버전은 finance.input.v0.2 / finance.output.v0.2다. workflow는 contract_review, billing_review, draft_invoice, revise_invoice, settlement_review, allocation_review다. diagnostic_status는 업무 근거 판정, run_status는 실행/검토 상태이며 서로 대체하지 않는다. INVALID_INPUT은 정식 FinanceOutput과 별도 오류 envelope다.

Backend DTO는 공식 OpenAPI의 ProjectDetail, ContractDetail, Payment/Invoice/Approval 응답에 매핑하며 세부 Schema는 references/official 원본을 사용한다. Mock read_epoch/actor registry/current snapshot/evidence envelope를 Backend의 확정 DTO 필드로 오인하면 안 된다. Request Receipt는 원래 path·tuple·key·hash, Response Receipt는 생성된 새 tuple·결과를 유지한다. Replay는 과거 결과이며 새 승인 후보를 자동 생성하지 않는다.

Frontend는 simulation=true를 항상 표시하고 미확인 금액 null을 0으로 표시하지 않는다. 한국어 frontend_summary, 과거 historical_invoice_amount_due_krw와 현재 current_outstanding_krw, blockers와 evidence_ids를 함께 소비한다. B18/B19 수신 요청은 후보이고 Finance는 실제 Approval Request/Decision을 호출하지 않는다. B35~39는 이후 14_MULTI_AGENT_INTEGRATION의 공통 mapping 결정 지점이다.

최종 Mock Handoff/Schema 검증은 FIN-T31~35, FIN-ID05/07 및 Demo A/D/E/F에서 수행했다. 실제 수신 확인·ack·통합 QA는 NOT_TESTED다. STEP06 또는 실제 통합 작업은 사용자 승인 전 시작하지 않는다.
