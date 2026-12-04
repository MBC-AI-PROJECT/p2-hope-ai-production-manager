# Runtime Dependency
Option A를 사용자 지시에 따라 채택했다. main base에는 의존할 공통 Agent Runtime이 없다는 기존 감사 결과를 전제로 최소 독립 모듈만 작성했다.
표준 라이브러리 외 의존성/설치 없음. 다른 Agent 코드 복사/import 없음. 선택한 최소 모듈은 contracts, references, mock_adapter, runtime, explanations, CLI다.
향후 공동 Runtime 연결은 I/O Schema와 Adapter 경계에서 검토한다. 기존 branch에서 임의 공급하지 않는다.
장점: 오프라인 독립 개발 및 고정 계약 검증이 가능하다. 비용: I/O/ledger 일부 중복과 향후 인터페이스 변환이 필요하다. 현재 ledger는 영속/다중 Worker를 지원하지 않는다.
Option B의 공동 승인 commit 공급 및 통합 검증은 별도 승인 과제다. STEP 02에서 운영 adapter 확장이나 공통 Runtime 변경은 하지 않았다.

## STEP 03
Option A 및 표준 라이브러리만 유지. 추가 module multi_target는 Runtime 내부 확장이다. 다른 Agent import, 공통 Runtime 수정, 패키지 설치 없음.
외부 Producer 파일 의존은 X08 원본 보존 감사 테스트 한 개의 읽기 전용 확인에만 존재한다. 실행 Runtime은 이를 읽지 않는다. 다른 환경에서 원본 파일이 없으면 그 테스트는 skip / X08 NOT_TESTED로 처리해야 한다.
페이지 상한은 고정 4. cache/timeout 차단은 단일 Runtime 메모리 범위다. 영속/다중 Worker 보호는 여전히 미지원.

## STEP 04 보안·의존성 감사
새 외부 의존성 없음. production AST import에서 HTTP/DB/network/subprocess/ctypes 모듈 발견 0. 실제 외부 호출·승인 실행 0.
audit_support는 unittest 전용이며 계측 결과를 별도 파일에 기록한다. Python audit hook은 OS sandbox 보장이 아니다.
메모리 cache와 timeout 중복 차단은 동일 Runtime 범위다. 여러 Worker/프로세스나 재시작 이후 영속 멱등성은 미지원이다.
X08은 Producer 파일의 읽기 전용 보존 감사에 한정된다. Runtime은 Producer 코드를 import/호출하지 않는다.
