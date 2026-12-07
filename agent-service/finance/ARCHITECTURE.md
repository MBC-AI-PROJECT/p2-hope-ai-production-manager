# Finance 아키텍처

승인 V0.2의 결정적 Python Runtime + Mock Adapter + 인메모리 Journal을 구현했다. Backend 계산과 사람 승인을 대체하는 엔진이 아니다.

| 파일 | 책임 |
|---|---|
| schema_guard.py | 중복 key·float token·NaN/Infinity 거부, bool 제외 정수, Draft 2020-12·format 검사, RFC8785 Hash |
| permission_gate.py | 불변 Principal의 project/contract/workflow 교집합, default deny |
| reference_integrity.py | 원본 5개 크기/Hash 및 OpenAPI 기존 계약 불변 검사 |
| mock_adapter.py | 신뢰 bundle 복사·Hash 검증, 두 번째 권한 검사, 고정 Mock 응답·호출 원장 |
| context_reader.py | 목록 최대 100페이지×100행, cursor/ID 중복·최신 문서 선택 |
| evidence_validator.py | 합성 actor registry·scope·epoch·문서 tuple·Snapshot 근거 |
| workflow_engine.py | FIN 기능 순서, 원본 금액 보존, 중단 및 후보 인계 |
| journal.py | RLock 기반 원자 claim, 요청/응답 Receipt, 불변 복사 Audit Event |
| output_mapper.py / handoff.py | 한국어 출력·의미 검사·수신자 B18 요청 mapping, 호출 없음 |
| synthetic.py / fixtures/ | 테스트 harness와 고정 합성 timeline. 공식 원본과 별도 |

각 실행의 상태는 별도 Execution 객체에 둔다. Journal과 Adapter만 명시적으로 공유할 수 있다. 실제 동시 실행 검사는 첫 Mutation을 대기시킨 상태에서 두 번째 요청을 넣어 IN_PROGRESS와 단일 B30을 확인한다.

## 멱등 계약

업무 키는 namespace·contract·operation·논리 대상/의미 버전의 Canonical JSON SHA-256이다. run_id는 제외한다. B33은 논리 target_id·요청 버전·현재 Snapshot 참조를 사용한다. request hash에는 실제 document_version_id path와 reason을 포함한 body가 들어간다.

입력·Principal·bundle·업무 키 검사 후 Journal을 조회한다. 성공 Receipt 재전달은 최신 금융 상태 인증이 아니며 새 인계 후보를 만들지 않는다. 같은 key/다른 hash는 충돌이다. IN_FLIGHT이면 추가 Mutation 없이 IN_PROGRESS다. Timeout/503/무효 Mutation 응답은 OUTCOME_UNKNOWN으로 남기고 자동 재전송하지 않는다. 알려진 409는 FAILED_KNOWN이며 새 key로 우회하지 않는다.

요청 tuple과 응답 tuple은 별도다. B33 응답의 새 ID를 원래 request hash에 넣지 않는다. Audit Event 조회는 복사본이라 소비자가 기존 이력을 바꾸지 못한다. Memory를 직접 변경할 수 있는 악성 Python 프로세스까지 격리하는 보안 sandbox는 아니다.

빈 Journal은 미실행 증거가 아니다. `fresh_synthetic_session=False`가 기본이며 이 상태에서 신규 Mutation을 차단한다. 고정 CLI fixture에 한해 신뢰 harness가 격리 합성 session을 승인한다. 영속 저장·검증 Receipt import·다중 프로세스 lock은 제공하지 않는다.

## STEP 05 검증 보완

Request Hash는 path/body뿐 아니라 요청 document_reference 전체를 포함한다. content_hash/payment_snapshot_hash만 다른 재전달도 충돌한다. 성공 응답 tuple은 별도 Receipt에 저장한다. 잘못된 ID/tuple은 새 인계 후보 없이 중단한다. 확정된 409 호출 결과는 FAILED_KNOWN, 불명확 Timeout/5xx는 OUTCOME_UNKNOWN이다. 검증 근거는 FIN-ID01~08, FIN-T46~48, FIN-H11이다.
