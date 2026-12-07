# STEP03 Known Issues & Limitations

2026-12-07. QA 완료, 제품 DONE, 팀 승인, 운영 승인은 서로 다르다.

| 항목 | 상태 | 영향 및 필요한 결정 |
|---|---|---|
| MASTER V0.3 감사 Hash 65자리 | REVIEW_REQUIRED | 원본 감사 오류의 정정 근거를 사용자·CT가 확인. 임의 수정 금지 |
| 운영 TrustAnchor 승인 | REVIEW_REQUIRED | 운영 진입 금지. 합성 anchor를 운영 승인으로 사용하지 않음 |
| MASTER V0.4 공동 승인 | REVIEW_REQUIRED | 공동 검토안 유지 |
| 실제 Backend/제품 Agent/LLM/메일 통합 | NOT_TESTED | 금지된 외부 호출을 하지 않았음. Mock 성공은 통합 성공이 아님 |
| 실제 사람 인증·고객 최종 수락·계약/가격 확정 | NOT_TESTED | 합성 사람 검토 및 제안 범위에 한정 |
| OS 전체 네트워크 차단 | NOT_TESTED | Python audit 문맥과 독립 CLI 프로세스만 계측 |
| 팀원의 실제 재현·공식 Drive 게시·GitHub 게시 | NOT_TESTED | 이번 작업은 개발자 측 독립 재현 및 로컬 문서화 |
| SOURCE_HANDOVER 향후 Commit 포함 위험 | REVIEW_REQUIRED | 현재 ignore 아님. 승인된 파일 목록 검토 필요 |
| 일반 한국어 이해 정확도 | NOT_TESTED | 기존 제한 문법/규칙 기반 Engine이며 범용 LLM 성능을 주장하지 않음 |
| 시간 절감률·생산성 향상률 | NOT_TESTED | 수동 업무와 비교 실험하지 않음 |

이번 QA에서 구현 오류 3건을 수정했다: 촬영일 감소 시 최소 구속·계약 조건 확인, 장비 호환성, 장소 변경 이동·허가·설비 확인 문구 누락.
계약/enum/API/권한을 확장하지 않고 영향 설명만 보완했다. 원래 235개 테스트를 삭제하거나 완화하지 않았다.
저장된 기존 Analysis/Proposal/Review를 이 설명으로 소급 수정하지 않았다. 새 분석에서만 새 설명을 산출한다.
이전 42건 추적표의 T23/T26/T27/T32 미검증은 이번 실제 입력/Mock/Journal 실행으로 P0 Offline 범위에서 검증했다.
외부 통합이나 최종 고객 승인까지 PASS로 확대하지 않는다.

STEP05 진입은 사용자·CT의 별도 검토 사항이다. 로컬 QA 자료는 검토에 사용할 수 있지만 STEP04/STEP05와 Git 작업은 진행하지 않았다.
