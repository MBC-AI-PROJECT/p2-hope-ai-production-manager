# STEP08 구현 계획

기준44e02c4, 원격 일치 확인. 기존 NOT_PUSHED 기록 보존. 유료 요청/Git mutation 금지.

1. 별도 producer_live_safety.py: 실험 ID/범위/만료 승인, OS 파일 lock, 원자 교체+fsync JSON 원장, 독립 소진 marker. 소진 marker 생성 이후 어떤 실패에도 자동 복구하지 않음. 소유 프로세스만 계속 사용할 수 있고 새 프로세스는 읽기 진단만 가능. 같은 승인 재시도 금지.
2. 예약과 usage를 다른 필드로 기록하고 사례/전체 금액·횟수를 디스크 상태 기준 검사. 불확실 요청도 예약 유지. record 손상/쓰기 실패는 fail closed. 단일 호스트 local filesystem 전제; 사용자/admin 파일 삭제나 악의적 코드 변경까지 방어하는 인증 시스템 아님.
3. BatchDeadline은 monotonic240초 후보. 요청timeout을 remaining과30초 중 작은 값으로 제한, 사례120초 유지, batch 외부 asyncio timeout 추가. approval scope에 batch/모델/limits/budget/입력 및 Mock 데이터/관련 코드 해시 포함.
4. 기존 adapter에 선택적 gate hook 추가(Stub 회귀 유지), 실제 HTTP는 gate 필수. CLI prepare는 false bindings만, live는 새 실험승인 및 private store 필요. 실승인 파일 작성 없음.
5. 실제 원장은 사용자 LocalAppData 전용 위치 및 제한 ACL 필요. 테스트는 ignored temp의 가짜 승인/원장만 사용하고 네트워크 차단. 공유 증거에는 테스트 결과·코드 해시만, 실행 원장/승인 비포함.
6. 신규 tests: 재시작/subprocess/동시 소비·예약, crash후보존, 손상/쓰기실패, 만료/범위, timeout/추가요청, 미승인과Mock-only. 영향 회귀49+116은 신규와 분리해1회 실행. 원본 Schema/Fixture/기존증거 hash 유지.
