# Backend 연결 준비 및 인계 — 2026-12-03

상태: 기존 B04/B06/B07/B08/B09 Adapter 재사용. 인증된 실제 조회 **NOT_TESTED**, 실제 쓰기 **차단**.
HTTP Mock 검증은 실제 Backend·DB 통합 검증과 별개다. Backend 소스·공통 계약·DB는 변경하지 않았다.

## 확인 기준과 현재 환경

- 공식 Agent 작업 폴더의 `feature/ai-communication-mock`, HEAD `290525d572d3b1d772cf35f416984629aa52fec4` 유지.
- Backend sibling `../p2-backend-local-9d59533`의 detached HEAD는 `9d59533b344778234f917ec58987f4b2e9a74ad9`.
  GitHub 연결의 읽기 전용 branch GET으로 최신 `feature/backend-data`도 같은 SHA임을 재확인했다. fetch/checkout은 하지 않았다.
- `backend/api/export_contract.py`의 `0.7-candidate`, 응답 `schema_version=1.1`을 구분한다. 후보 계약을 공동 승인으로 취급하지 않는다.
- [현재 PC Backend 조회 재현 기록](https://docs.google.com/document/d/1uRYGggUlxdIfhB_VQfaNDTL0AroCoaPg6EZ46-x9SV4/edit)의 후속 기록은 Python/설치/pip check까지 PASS이고 DB·HTTP는 NOT_TESTED다.
  담당자의 과거 B04/B06 PASS를 이 PC의 현재 통합 성공으로 복사하지 않는다.
- 현재 Codex 실행 프로세스에서 `P2_DEMO_READ_TOKEN`, `P2_DEMO_AGENT_TOKEN`, `P2_DEMO_AGENT_PRINCIPAL_ID` 모두 UNSET. 존재 여부만 확인했다. 다른 PowerShell의 설정 상태를 이 결과로 단정하지 않는다.
- 현재 `127.0.0.1:8000`의 python 리스너 확인. 인증 헤더 없는 B04 GET **1회 → HTTP503**.
  request_id 존재만 확인했다. 오류 본문·환경변수 값은 출력하지 않았다. 정상 인증/DB/B04 PASS가 아니며 상세 원인은 확인 불가다.
- `.env`, API Key, 프로세스 전체 명령행에 접근하지 않았고 서버를 새로 시작하지 않았다.

## 기존 Adapter 인터페이스

`backend_adapter.BackendAdapter`는 설정을 생성자에서 주입받으며 `.env`를 읽지 않는다.
다음은 승인된 host에서 호출할 통합 인터페이스 예시다. 이 예시의 실제 네트워크 실행은 NOT_TESTED다.
`trusted_read_token`은 host가 비공개로 제공하는 Backend 조회 자격증명이며 OpenAI 키가 아니다.

```python
backend = BackendAdapter(
    base_url="http://127.0.0.1:8000",
    read_token=trusted_read_token,
    project_ids={"PRJ-001"},
    allow_network=True,
    allow_writes=False,
    timeout=10,
)
try:
    project = await backend.get_project("PRJ-001")
    emails = await backend.get_project_emails("PRJ-001")
finally:
    await backend.close()
```

이 구성에는 write token이 없으며 B07/B08을 호출하지 않는다. 실제 조회 전 아래 조건을 확인한다.
BackendAdapter는 HTTPS 또는 loopback HTTP만 허용하고 TLS 검증, `trust_env=False`, redirect 차단, 자동 재시도 없음 정책을 유지한다.
실제 읽기 실패 시 Fixture/Fake로 전환하지 않는다. `BackendError.code/http_status/request_id`만 안전하게 보고한다.

| API | 기존 async method / 입력 | 연결 시 확인 |
|---|---|---|
| B04 | `get_project(project_id)` | 프로젝트 소속·합성 자료·revision·요구사항 |
| B06 | `get_project_emails(project_id)` | 모든 cursor 페이지, 이메일 중복/소속/한도, 부분 조회 성공 처리 금지 |
| B07 | `update_requirements(project_id, expected_revision=..., requirements=..., source_email_id=..., idempotency_key=...)` | non-null 확인값의 변경분만, revision 충돌 시 중단 |
| B08 | `create_draft(payload, idempotency_key=...)` | Agent 단일 등록 주체, 영수증 반환, expected_revision 임의 추가 금지 |
| B09 | `get_draft(document_version_id, project_id=...)` | document_version_id로 조회, 소속/버전/hash/이력 일치 |

B07은 생략=보존, null=삭제 계약이므로 분석 unknown=null을 전달하지 않는다. 여러 이메일 근거를 가짜 단일 source_email_id로 묶지 않는다.
B08 성공/응답 불확실 체크포인트는 원래 principal·논리 작업·키·본문을 보존한다. B09 실패를 이유로 B08을 새로 등록하지 않는다.
B09의 승인 요약은 새 승인이나 발송 권한이 아니다. 현재 서비스가 B09까지 처리해도 전체 intake 승인을 완료한 것이 아니다.

## 실제 조회를 진행하기 위한 조건 — 한 번에 확인할 목록

1. Backend 담당자가 현재 8000의 app/config 및 503 원인을 확인하고 정상 조회 준비를 알린다. 이번 작업에서는 설정/DB를 수정하지 않는다.
2. 기존 합성 DEV 자료의 `PRJ-001 / EML-001`, revision과 허용 조회 범위를 확인한다. 다른 프로젝트·실고객 자료로 대체하지 않는다.
3. 사용자 또는 host가 **같은 실행 프로세스**에 조회용 인증을 비공개로 제공한다. 실제 값은 채팅/문서/FE/로그에 전달하지 않는다.
4. `APP_MODE=demo`, 실제 쓰기 비활성 및 write token/principal 미설정 조건을 유지한다.
5. B04/B06만 읽고 신규 evidence에 요청 경로·안전한 상태·합성 자료·revision·paging 판정을 남긴다. 이 조건은 아직 모두 확인되지 않았다.

## 실제 쓰기 전 별도 확보할 조건

전용 TEST Backend/DB, 합성 프로젝트와 문서, 실제 active Agent principal·role·project 권한,
read/write 인증 분리, 예상 revision, B07 변경값과 근거, B08 payload·멱등성키, B09 검증 범위,
요청 수·데이터 변경 범위에 대한 **명시적 승인**이 필요하다.

현재 Adapter는 `allow_writes=True`여도 **실제 HTTP 쓰기를 허용하지 않는다**.
MockTransport + 별도 mock write credential에서만 쓰기를 실행한다. 설정 하나로 실제 쓰기가 열리는 우회 경로는 없다.
위 조건을 확보한 뒤 별도 검토·테스트로 실제 TEST 쓰기 연결을 구현해야 한다. 현재는 B07/B08 실제 요청·DB 변경을 하지 않는다.

## 공동 검토 항목

- 실서비스 인증 및 project ACL: Agent Principal 검사와 Backend 공유 demo token만으로 정식 권한 완료를 주장하지 않는다.
- B08 project revision의 원자적 조건: 저장 직전 B04 확인과 B08 사이 경쟁 가능성. 계약에 없는 expected_revision을 임의 전송하지 않는다.
- 영속 run/checkpoint, 승인·문서 검증·intake 종료 및 사람 답변 저장·재개 API.
- 추가 제작 조건 저장과 여러 이메일 근거 저장 방법. G03을 Human Clarification 재개로 쓰지 않는다.

세부 구현·193개 기존 검증은 [Backend Service 기술 문서](BACKEND_SERVICE_INTEGRATION_2026-12-03.md),
이번 인계의 최종 실행 결과는 [통합 인계 보고](INTEGRATION_HANDOVER_2026-12-03.md)를 따른다.
