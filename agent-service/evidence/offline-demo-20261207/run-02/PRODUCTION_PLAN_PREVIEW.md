# Producer Offline Preview — 합성 Fixture 재생

**DEMO / FIXTURE_REPLAY / 실제 LIVE 출력 아님. 사람 승인·저장·견적 진행 없음.**

Project `MOCK-PRD-P01-NORMAL` · revision 1 · Snapshot `MOCK-SNAPSHOT-P01-NORMAL`

구조화된 제작 계획 초안 검토 가능, 비용·가용성·정책 미확인

판정 GO · 업무 상태 REVIEW_REQUIRED · can_submit_estimate=false

날짜는 원본 고정 합성 시나리오의 날짜이며 12월9일 발표일에 맞춰 변경하지 않았다.

## Option A — 단일 카메라 집중형

단일 장소 2일, 직원 인터뷰와 시설 B-roll, 1카메라 구성 제안

결과물: 4K 홍보영상 3분 1편
후반 범위: 편집, 색보정, 음향 정리, 기본 자막, 수정 1회
장단점: 조명/구도에 집중, 인터뷰 각도 제한

| 구분 | 항목 | 수량 | 일수 | 작업일 | 단가 참조 |
|---|---|---:|---:|---|---|
| crew | 촬영감독 | 1 | 2 | 2026-12-06, 2026-12-07 | RATE-P-03 v1 |
| crew | 촬영 보조 | 1 | 2 | 2026-12-06, 2026-12-07 | RATE-P-04 v1 |
| crew | 조명감독 | 1 | 2 | 2026-12-06, 2026-12-07 | RATE-P-05 v1 |
| crew | 동시녹음 | 1 | 2 | 2026-12-06, 2026-12-07 | RATE-P-07 v1 |
| equipment | 카메라 세트 | 1 | 2 | 2026-12-06, 2026-12-07 | MOCK-RATE-E-01 v1 |
| equipment | 렌즈 세트 | 1 | 2 | 2026-12-06, 2026-12-07 | MOCK-RATE-E-02 v1 |
| equipment | 조명 세트 | 1 | 2 | 2026-12-06, 2026-12-07 | MOCK-RATE-E-03 v1 |
| equipment | 동시녹음 세트 | 1 | 2 | 2026-12-06, 2026-12-07 | MOCK-RATE-E-04 v1 |
| equipment | 삼각대 | 1 | 2 | 2026-12-06, 2026-12-07 | MOCK-RATE-E-05 v1 |
| equipment | 데이터 백업 저장장치 | 1 | 2 | 2026-12-06, 2026-12-07 | MOCK-RATE-E-06 v1 |
| post_production | 편집 및 기본 자막 | 1 | 3 | 2026-12-08, 2026-12-09, 2026-12-10 | RATE-P-08 v1 |
| post_production | 색보정 | 1 | 1 | 2026-12-10 | RATE-P-09 v1 |
| post_production | 수정·최종 검수 | 1 | 1 | 2026-12-11 | RATE-P-08 v1 |
| post_production | 인터뷰 음향 정리 | 1 | 1 | 2026-12-10 | 미확정 v- |

### 일정

```json
[
  {
    "phase_id": "A-PH1",
    "phase": "pre_production",
    "task": "대본/촬영계획/장소 점검",
    "start_date": "2026-12-03",
    "end_date": "2026-12-05",
    "depends_on": [],
    "state": "proposed",
    "source_refs": [
      "REF-EMAIL",
      "REF-KB"
    ]
  },
  {
    "phase_id": "A-PH2",
    "phase": "production",
    "task": "인터뷰 및 시설 촬영",
    "start_date": "2026-12-06",
    "end_date": "2026-12-07",
    "depends_on": [
      "A-PH1"
    ],
    "state": "proposed",
    "source_refs": [
      "REF-EMAIL",
      "REF-KB"
    ]
  },
  {
    "phase_id": "A-PH3",
    "phase": "post_production",
    "task": "편집·음향·색보정·자막",
    "start_date": "2026-12-08",
    "end_date": "2026-12-10",
    "depends_on": [
      "A-PH2"
    ],
    "state": "proposed",
    "source_refs": [
      "REF-EMAIL",
      "REF-KB"
    ]
  },
  {
    "phase_id": "A-PH4",
    "phase": "review_revision",
    "task": "고객 검토 및 수정 1회",
    "start_date": "2026-12-11",
    "end_date": "2026-12-11",
    "depends_on": [
      "A-PH3"
    ],
    "state": "proposed",
    "source_refs": [
      "REF-EMAIL",
      "REF-KB"
    ]
  },
  {
    "phase_id": "A-PH5",
    "phase": "delivery",
    "task": "최종 4K 3분 1편 납품",
    "start_date": "2026-12-12",
    "end_date": "2026-12-12",
    "depends_on": [
      "A-PH4"
    ],
    "state": "proposed",
    "source_refs": [
      "REF-EMAIL",
      "REF-KB"
    ]
  }
]
```

### 위험·가정

- 검토 및 수정이 하루에 집중 → 고객 검토 시간과 편집 인력 가용성 확인 (medium, open)
- 대본 및 고객 제공 장소의 실제 준비 상태 확인 필요
- 가격·예약·고용·실제 납품 가능성 미확인

## Option B — 2카메라 인터뷰 커버리지형

단일 장소 2일, 직원 인터뷰와 시설 B-roll, 2카메라 구성 제안

결과물: 4K 홍보영상 3분 1편
후반 범위: 편집, 색보정, 음향 정리, 기본 자막, 수정 1회
장단점: 인터뷰 동시 각도 확대, 인력·장비 비용과 세팅 검토 필요

| 구분 | 항목 | 수량 | 일수 | 작업일 | 단가 참조 |
|---|---|---:|---:|---|---|
| crew | 촬영감독 | 1 | 2 | 2026-12-06, 2026-12-07 | RATE-P-03 v1 |
| crew | 촬영 보조 | 1 | 2 | 2026-12-06, 2026-12-07 | RATE-P-04 v1 |
| crew | 조명감독 | 1 | 2 | 2026-12-06, 2026-12-07 | RATE-P-05 v1 |
| crew | 동시녹음 | 1 | 2 | 2026-12-06, 2026-12-07 | RATE-P-07 v1 |
| crew | 추가 카메라 오퍼레이터 | 1 | 2 | 2026-12-06, 2026-12-07 | 미확정 v- |
| equipment | 카메라 세트 | 2 | 2 | 2026-12-06, 2026-12-07 | MOCK-RATE-E-01 v1 |
| equipment | 렌즈 세트 | 2 | 2 | 2026-12-06, 2026-12-07 | MOCK-RATE-E-02 v1 |
| equipment | 조명 세트 | 1 | 2 | 2026-12-06, 2026-12-07 | MOCK-RATE-E-03 v1 |
| equipment | 동시녹음 세트 | 1 | 2 | 2026-12-06, 2026-12-07 | MOCK-RATE-E-04 v1 |
| equipment | 삼각대 | 2 | 2 | 2026-12-06, 2026-12-07 | MOCK-RATE-E-05 v1 |
| equipment | 데이터 백업 저장장치 | 1 | 2 | 2026-12-06, 2026-12-07 | MOCK-RATE-E-06 v1 |
| post_production | 편집 및 기본 자막 | 1 | 3 | 2026-12-08, 2026-12-09, 2026-12-10 | RATE-P-08 v1 |
| post_production | 색보정 | 1 | 1 | 2026-12-10 | RATE-P-09 v1 |
| post_production | 수정·최종 검수 | 1 | 1 | 2026-12-11 | RATE-P-08 v1 |
| post_production | 인터뷰 음향 정리 | 1 | 1 | 2026-12-10 | 미확정 v- |

### 일정

```json
[
  {
    "phase_id": "B-PH1",
    "phase": "pre_production",
    "task": "대본/촬영계획/장소 점검",
    "start_date": "2026-12-03",
    "end_date": "2026-12-05",
    "depends_on": [],
    "state": "proposed",
    "source_refs": [
      "REF-EMAIL",
      "REF-KB"
    ]
  },
  {
    "phase_id": "B-PH2",
    "phase": "production",
    "task": "인터뷰 및 시설 촬영",
    "start_date": "2026-12-06",
    "end_date": "2026-12-07",
    "depends_on": [
      "B-PH1"
    ],
    "state": "proposed",
    "source_refs": [
      "REF-EMAIL",
      "REF-KB"
    ]
  },
  {
    "phase_id": "B-PH3",
    "phase": "post_production",
    "task": "편집·음향·색보정·자막",
    "start_date": "2026-12-08",
    "end_date": "2026-12-10",
    "depends_on": [
      "B-PH2"
    ],
    "state": "proposed",
    "source_refs": [
      "REF-EMAIL",
      "REF-KB"
    ]
  },
  {
    "phase_id": "B-PH4",
    "phase": "review_revision",
    "task": "고객 검토 및 수정 1회",
    "start_date": "2026-12-11",
    "end_date": "2026-12-11",
    "depends_on": [
      "B-PH3"
    ],
    "state": "proposed",
    "source_refs": [
      "REF-EMAIL",
      "REF-KB"
    ]
  },
  {
    "phase_id": "B-PH5",
    "phase": "delivery",
    "task": "최종 4K 3분 1편 납품",
    "start_date": "2026-12-12",
    "end_date": "2026-12-12",
    "depends_on": [
      "B-PH4"
    ],
    "state": "proposed",
    "source_refs": [
      "REF-EMAIL",
      "REF-KB"
    ]
  }
]
```

### 위험·가정

- 검토 및 수정이 하루에 집중 → 고객 검토 시간과 편집 인력 가용성 확인 (medium, open)
- 대본 및 고객 제공 장소의 실제 준비 상태 확인 필요
- 가격·예약·고용·실제 납품 가능성 미확인

## 근거와 검토 조건

근거: MOCK-CHUNK-P01-NORMAL
출처 참조: REF-PROJECT, REF-EMAIL, REF-KB

가격 합계는 계산하지 않았다. 예비비·Producer Fee 금액은 null, 정책 pending_review. 가용성은 unverified.

- contingency_policy_pending
- producer_fee_policy_pending
- option_storage_pending
- budget_calculation_not_run
- human_availability_review
- mock_evidence_not_live
- required_cost_mapping_missing
