# V3.4 Agent 응답 Projection 최소 범위 검토

검토일: 2026-12-08 KST. 판정: **후보의 최소 직렬화 연결 검증 PASS / 제품 반영 및 live E2E REVIEW_REQUIRED**.

## 범위와 근거

`14_MULTI_AGENT_INTEGRATION/AGENTS.md`, V3.4 `HANDOVER.md`, `agent-projection-review.patch`, 두 candidate 파일, 기존 `projection-check-results.json` 및 `check_projection.py`, 원본 `service.py`, `service_final_readonly.py`, `frontend.py`, `final_readonly_flow.py`, `agent_runtime.py`를 확인했다. 기존 순수 projection 검사는 재실행하지 않았다.

현재 branch는 `feature/ai-multi-agent-integration`이며 기존 변경·미추적 파일이 존재한다. 이 검토는 해당 파일을 수정하지 않았다. Git 소유권 검사에는 명령 단위 `safe.directory`만 사용했으며 전역 설정을 변경하지 않았다.

## 확정된 사항

- 후보 `service_final_readonly.py`는 해당 실행의 `result.stages`를 executor 반환값 `diagnostic_handoff`에 싣는다. `service.py`는 반환값을 허용 목록으로 정제한 후 해당 `run_id`의 `workspace`에 저장한다. 기존 `/agent/v1/runs/{run_id}/result`가 이 workspace를 envelope와 JSON으로 직렬화한다. 전역 `last_result.flow`를 읽어 다른 run에 붙이는 연결은 없다.
- 완료된 기존 run에 필드를 소급 추가하지 않는다. projection 없는 기존 host 결과는 원본 서비스와 동일한 workspace를 반환했다.
- 허용된 고정값 6개와 단계 상태 3개만 공개된다. 원본 host payload와 추가 필드는 JSON 응답에 노출되지 않았다.
- `False`와 정수 `0`을 구분한다. `execution_enabled=0`, `customer_acceptance=0`, `business_api_calls=False/0.0`은 진단 필드를 생략하며 원래 host 상태를 변경하지 않았다.
- 동일 서비스의 두 run에 서로 다른 상태를 반환하고 원본 payload를 변경해도 첫 run의 진단 snapshot은 유지됐다. 기존 owner 검사도 타 owner GET에 403을 반환했다.
- facade의 `human_approval` 표시는 원본과 동일하다. host의 승인 값과 견적 금액은 변하지 않았다. 단, 이 검사의 승인·4,912,600원은 합성 메모리 입력이며 실 Backend B20/B21 검증으로 해석하지 않는다.
- 기존 document project 불일치 차단은 유지된다.

## 신규 실행 검증

`check_serialization.py`는 후보/원본 service 소스를 메모리에 로드하고 합성 executor를 주입한다. 서비스의 실제 `start` 및 ASGI GET 직렬화 경로만 호출한다. 서버 listener, 네트워크 HTTP 요청, DB, 실제 Agent/PM flow 실행은 없다.

실행 명령(워크스페이스 루트):

```powershell
& './12_COMMON_RUNTIME_ENVIRONMENT/.venv-integration/Scripts/python.exe' -B 'artifacts/frontend-e2e-20261208/v34/projection-review/check_serialization.py'
```

실제 실행 결과: exit 0, 신규 6개 assertion 그룹 PASS. 상세 근거: `serialization-results.json`. 기존 순수 함수 검사의 반복이 아니라 기존 serialization 경로와 연결된 동작 검사다.

## 경고와 남은 요구

- projection은 **신뢰된 host executor의 진단 주장**을 정제하는 기능이다. enum과 고정값 검사는 실제 업무 수행·입력 최신성·승인의 독립 증명이 아니다. `mode='business'`의 다른 승인된 executor도 같은 모양의 진단을 만들 수 있다. 이를 live PM 완료나 업무 쓰기 권한으로 표시해서는 안 된다.
- 입력 모드는 fresh GET baseline 이후 로컬 snapshot replay다. 원본 factory의 B04/B17/B21/B16 조회 및 baseline 비교가 선행하는 것을 정적으로 확인했다. 이번 검토는 실제 Backend GET이나 factory 전체 flow를 재실행하지 않았으며 여러 GET의 원자적 snapshot도 보장하지 않는다.
- 단계 값이 허용되지 않으면 필드 전체가 생략된다. `stages` 또는 개별 stage가 dict가 아닌 비정상 내부 결과는 factory의 기존 예외 처리로 BLOCKED가 될 수 있다. 현재 `run_final_readonly_flow`의 정상 반환 구조는 dict이며, 외부 임의 payload 지원을 확장하는 요구는 이번 최소 범위에 없다.
- 담당자 반영 전 candidate/base hash 재확인, `/result` 선택적 확장 필드 계약 검토, 허용된 실제 진단 run에 대한 브라우저 E2E 및 최종 캡처는 **미실행**이다. 현재 8010 응답에 진단 필드가 제공된다고 주장하지 않는다.
- Backend V0.15, 승인 견적 4,912,600원, B20 approved, 기존 6개 캡처는 이전 보존 근거로 유지한다. 이번 검토는 그 상태를 새로 조회하거나 바꾸지 않았다.

제품·candidate·patch 수정, 8010/5173/8000 재시작, DB/HTTP 쓰기, Migration/Seed, Analytics 활성화, merge/rebase/reset/commit/push는 수행하지 않았다. 신규 파일은 `projection-review/` 내부에만 작성했다. 15:00 freeze가 적용 권한을 뜻하지 않는다.
