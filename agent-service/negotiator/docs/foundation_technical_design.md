# Foundation Technical Design — V0.2 구현

## 목적과 근거

원문 계약을 보존하면서 오프라인 분석의 입력 신뢰·관계 무결성·저장 기반을 마련한다.
`SOURCE_HANDOVER_20261204/00_README_PROVENANCE.md`를 먼저 읽고 설계 V0.2,
Source Audit, 최초 지시서 추출본, 설계 V0.1 및 Reference JSON 4개를 확인했다.
최초 지시서의 원본 바이트 동일성은 NOT_TESTED다. 이전 JCS 설치·19개 테스트·STEP01-F 문서는 보존했다.
MASTER V0.3 감사 Hash 형식 이상과 미승인 운영 anchor 때문에 실제 운영 신뢰는 확립되지 않았다.
합성 검증용 Foundation 코드는 운영 승인과 분리되어 있다.

## 데이터 흐름

`verify_foundation(request_json, context_json, run_context, manifest, trusted_anchor=..., source_root=...)`
순서는 엄격 JSON 파싱 → Input Schema → Reference 무결성 → ManifestRef 일치 → Context 검증이다.
실패는 BLOCKED 또는 REVIEW_REQUIRED이며 자동 보정·원격 조회·새 ID 생성은 하지 않는다.
ContextResult는 Foundation 검증 DTO이며 최종 Negotiator Output으로 표시하지 않는다.

`validate_context`는 Schema를 통과한 객체의 관계를 검사한다. 별도 호출자는 Reference 검증을
먼저 수행해야 한다. RunContext는 Launcher가 공급하며 고객 입력에서 만들지 않는다.
V0.2 RunContext에 독립 ID 필드가 없으므로 `run_context_id == run_id`로 해석했다.
이 구현 해석은 CT 검토 대상이며 shared 계약을 변경하지 않았다.

## Context 검증

실행 ID·project 소유권, 현재 Revision, Bundle Hash, Backend payload Hash,
SupportingRecord Hash, RecordLink의 대상·종류·pointer, 중복 ID·순환 참조를 검사한다.
BackendRecord payload는 로컬 V0.12-candidate의 대응 Schema를 사용한다.
견적과 계획은 list/detail의 최신 버전과 baseline Hash를 대조한다.
`baseline_plan=null`은 complete 빈 목록에서만 허용한다. 누락·실패를 빈 계획으로 해석하지 않는다.
계획의 input_current 및 input_project_revision도 검사한다.

완전성 상태, 마지막 next_cursor, 중복 문서 ID를 확인한다. V0.2 Record에는 각 요청의
cursor 연결 정보가 없어 복수 페이지의 무누락 연결을 증명할 수 없다. 두 페이지 이상은
`NEG_PAGINATION_CHAIN_UNVERIFIABLE`로 REVIEW_REQUIRED다. 이 보수적 제한을 해제하려면
수집 계약의 별도 검토가 필요하다. 업무 범위를 조용히 축소하거나 자동 승인하지 않는다.

메일 원문·UTF-8 body_hash·source_message_id·received_at과 reply evidence, send_record,
전달 견적·수신 고객·메일 승인·검증을 결합한다. supporting 시각과 RunContext 생성 시각은
as_of 이후이면 차단한다. 조건·정책 참조는 지정 kind와 `/data`만 허용한다.
무응답 관측은 B06 수집 근거·관측 기간·전달 견적을 확인하며 Backend Evidence를 생성하지 않는다.
새 응답에 의해 대체된 응답, 불완전한 관측·최신성은 검토 대상으로 반환한다.

`review_matches`는 전체 Binding과 Hash 및 대상 Trace를 대조한다. Context, Evidence,
정책, 미해결 조건, 규칙, 검토 내용이 바뀌면 과거 Review를 재사용하지 않는다.
이 함수는 사람 신원 인증이나 실행 권한 부여 기능이 아니다.

## 저장 경계와 안전한 실패

Journal은 로컬 전용 파일만 사용한다. Context 검증과 사업 분류는 호출자 책임이다.
Schema를 통과한 합성 후보 Output을 트랜잭션 안에서 확정하고 commit 후에만 반환한다.
동일 요청은 원분석 provenance와 현재 Trace로 duplicate를 반환하며 Handoff는 null이다.
새 근거·Context 재분석은 이전 이력을 남기고 과거 Review 자동 재사용을 차단한다.
Handoff 의존 그래프 오류, 저장 결과 변조, 잠금·저장 실패는 정상 Handoff를 반환하지 않는다.
독립 로컬 Journal은 Backend DB가 아니며 사업 상태를 변경하지 않는다.

## 범위 밖

응답 7종 실제 분류, 협상 전략, 변경 영향 분석, 정책의 업무 판단, Human Review Workflow,
실제 Handoff 생성·실행, CLI 전체 Demo, Agent/Backend 통합은 NOT_TESTED다.
Schema의 enum과 구조 보존은 해당 업무 동작 구현·승인 성공을 뜻하지 않는다.
운영 anchor 배치·인증, 전원 상실·물리 디스크 장애, 외부 신뢰 저장소는 미검증이다.
기존 공식 Fixture 및 다른 Agent 구현은 수정하거나 호출하지 않았다.
