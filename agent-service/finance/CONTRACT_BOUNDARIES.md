# 계약 경계

## Tool

| 범위 | Tool |
|---|---|
| Mock READ | B04, B24, B27, B31, B32, B21 |
| Mock Mutation | draft_invoice의 B30, revise_invoice의 B33 |
| 후보 인계만 | B18, B19 |
| DENIED | B20, B25, B26, B28, B29, B34 |
| 향후 공동 mapping | B35~B39: 현재 호출 불가 |
| 기타·alias·URL | default deny |

Runtime과 Adapter 각각 Principal을 검사한다. HTTP Client, 업무 DB Adapter, LLM SDK가 없다. 오류 응답은 immutable bundle에 보존하고 외부 출력에는 code/status/request_id와 원본 Hash 참조, 빈 details projection 및 redacted=true를 제공한다.

## 문서 ID

target_id는 논리 Invoice 그룹, document_version_id는 특정 버전 문서 ID, target_version은 정수 버전이다. B32/B33/B18/B34 path는 document_version_id다. B18/B34의 경로 의미 확인은 호출 권한이 아니다.

B33 신규 요청은 완전한 B31 목록과 B32 응답의 전체 tuple을 대조한다. 구 ID·새 버전 조합, 논리 ID 오전달, hash 불일치, 교차 scope를 자동 수정하지 않고 차단한다. 성공하면 논리 ID 유지, 버전 +1, 새 문서 ID·두 hash를 확인한다. 과거 검증·승인은 재사용하지 않는다.

Backend Reference Commit `b4fa5561f9816471defd9bb931d4b9ff0586d211`의 invoice_service/history_repository를 Git 객체에서 읽었다. 최신 원격 HEAD 또는 Backend 실행 검증이 아니다. Invoice EXPECTED의 DOC-INVOICE-1→DOC-INVOICE-2와 일치한다.

## 금액과 증거

KRW는 bool 제외 정수 0..9007199254740991, payment는 양수다. 누락은 null/중단이며 0을 채우지 않는다. B24의 현재 잔액과 B32의 역사 청구액을 분리한다. 합계·차액 계산은 일관성 비교에만 쓰고 authoritative 금액을 생성하지 않는다. pending/배분을 새 확정 입금으로 차감하지 않는다.

content_hash/payment_snapshot_hash는 공식 예제 값을 사용한 합성 근거와 정확히 대조한다. Backend Hash 알고리즘을 재현하지 않는다. read_epoch, actor registry, unresolved/잔여 배분 근거는 Mock envelope이며 공식 Backend DTO에 추가한 필드가 아니다. 이 증거의 운영 수집·TrustAnchor는 공동 승인 전이다.
