# Production Plan Producer 호환성 검증 v0.2

TEAM HOPE · Data & Backend · STEP 04-15-E · REVIEW_REQUIRED

Producer Schema & Mock v0.1 원본의 SHA-256은 `a03b7e48fcf87d3eb6fc52c83e9325e6efca10b72239af0b40c7b9304b4c3f04`로 일치했다. 원본을 수정하지 않았다. 개정 전 기술 문서 v0.1은 보존했다.

## 계약과 매핑

- 계획 저장의 `producer_result`에 기존 `schema_version=p0-synthetic-candidate`와 upstream `result_version=0.1`을 허용한다. Native 형식은 프로젝트 ID, revision 및 snapshot ID가 URL, 현재 DB 값, 요청 봉투와 일치해야 한다. 원본 `ProducerOutput` 전체를 JSONB에 저장한다. 제작 목적·요약, 옵션, 인력·장비·일정·후반작업, 비용·위험·가정, 누락·충돌·질문, 근거·단가, 판단·handoff·중단 사유 및 비용 정책 값을 보존한다.
- Native 요청은 Producer 입력의 `source_registry`를 넘기고 기존 candidate의 외부 `source_refs`를 빈 목록으로 보낸다. 출처원장은 원본 값으로 보존하고 DB에서 계산한 진단을 별도 키에 저장한다. 프로젝트·이메일은 기존 합성 범위와 해시를 비교하고 정책 청크는 실제 단가 견적이 쓰는 정책 근거 검증기를 재사용한다. Mock 출처와 검증되지 않은 출처는 진단에 남긴다. 원본에서 주장한 사람 결정은 계획 승인으로 전환되지 않는다.
- 원본 비용 mapping은 항목 ID별 필수 비용 누락, 중복 참조, 별도 Producer Fee, 단가 등록 여부, 버전·단위·유효기간을 검사한다. 서버가 매핑한 항목은 진단으로만 노출한다. 견적에 적용되는 계산 입력과 승인 근거에는 기존 별도 검증 경로를 사용한다.
- Producer v0.1의 비용 정책은 `pending_review`이고 `handoff.can_submit_estimate`는 원본의 `false`를 보존한다. 사람의 진단 거부 기록은 가능하며 승인 시도는 `409 REVIEW_REQUIRED / producer_preview_review_required`로 차단된다. 이 버전에서 native preview를 견적으로 활성화하는 절차는 공동 계약이 필요하다.
- 별도 P0 합성 candidate의 `not_required` 옵션을 accepted로 검토하려면 human/approver가 예비비와 Producer Fee 각각의 제외 이유를 입력한다. 제외 이유는 검토 JSONB에 남고 B29 및 B14/B15에서 다시 확인한다. 이전 검토에 사유가 없으면 새 계획·검토가 필요하다. 기존 `fee_bps`와 인력 단가에 별도 비용을 합산하지 않는다. 계산이 아직 없다는 사실은 합성 정상 경로의 차단 사유가 아니다.

## 원본 시나리오 기대 결과

| 원본 사례 | 원본 결정 | 업무 판단 |
|---|---|---|
| P00-BASE | REVIEW | 제작 상세 조건 부족 |
| P01-NORMAL | GO | Mock 근거, 필수 비용 매핑 및 정책 미해결 |
| P02-MISSING | REVIEW | 촬영 일정 정보 누락 |
| P03-NO-EVIDENCE | REVIEW | 필수 근거 부족 |
| P04-SCHEDULE | REVIEW | 일정 충돌 |
| P05-BUDGET | REVIEW | 예산·범위 및 비용 매핑 검토 필요 |
| P06-RISK | NO-GO | 중대한 위험 및 옵션 없음 |

각 케이스는 진단용 저장을 지원하며 견적 단계 자격은 **REVIEW_REQUIRED**다. 검증 fixture의 route owner는 격리 TEST에만 생성하며, Mock 근거 ID를 실제 근거 레코드로 대체하지 않는다. 파생 fixture는 원본 `expected_output`과 `source_registry`를 그대로 담는다.

## OpenAPI와 인계

v0.8-candidate 28 operations / 97 schemas. 28개 operation 객체 동일. 기존 schema 변경 대상은 `SavePlan`, `PlanDetail`, `ReviewPlan`이다. 신규 DB migration과 API는 없다. B14/B15 및 B16/B17의 응답 구조는 유지한다. 기존 B17 detail scope에서 계획 링크를 확인할 수 있다. B16 목록 또는 견적 생성 응답에 계획 링크를 별도 필드로 노출하는 결정은 FE·BE 공동 검토 대상으로 둔다.

원본의 모든 업무 판단을 검증하는 JSON Schema 엔진을 도입하지 않았다. 실행 경계에 필요한 운영 필드는 타입으로 검증하며 일정·위험 등 비실행 설명 구조는 JSON으로 보존한다. 실제 Producer 런타임, 승인 가능한 Production KB, 비용 정책 협의, 승인된 native 출력의 견적 연결은 NOT_TESTED 또는 REVIEW_REQUIRED다.

```powershell
Set-Location 'C:\workspace\p2-hope-ai-production-manager'
.\scripts\verify_rag.ps1 -IncludePostgreSQL
.\.venv\Scripts\python.exe -B -m backend.api.export_contract (Join-Path $env:TEMP 'p2-producer-contract')
git diff --check
```

## 실행 결과

- **PASS** — 실제 격리 PostgreSQL 18.7에서 전체 192 PASS / 0 FAIL / 0 SKIP. 기존 184개 및 신규 8개. 기존 Alembic 경고 2건, 41.06초.
- **PASS** — 일곱 사례 각각 API 201 저장, 200 재조회, 원본 필드 및 출처원장 동등, 사람의 실행 승인 요청 409, 승인 및 견적 링크 미생성. 별도 합성 정상 사례 B29 → B14/B15 및 기존 승인 회귀도 통과했다.
- 첫 회귀에서 원본의 가상 프로젝트 6개가 기존 seed에 없어 404였다. TEST fixture에 route owner만 구성하고 출처의 Mock 상태를 그대로 유지하여 검증했다.
- 전체 실행 로그는 `C:/Users/EZ/AppData/Local/Temp/p2-plan-test-pcyryygj/pytest.txt`다. 독립 loopback TEST 클러스터만 사용했고 테스트 후 종료했다. DEV 및 RESTORE 변경은 없다.
