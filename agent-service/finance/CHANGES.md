# Finance 변경 기록

## 2026-12-07 — STEP 02-B~04

- 기존 Visual Studio NuGet 검증 라이브러리로 공식 CPython NuGet 패키지 무결성·Repository 서명 Valid 확인 후 Workspace 독립 경로에 압축 해제했다. Windows Installer는 실행하지 않았다.
- Finance 전용 `.venv`와 승인된 직접·필수 전이 패키지를 구성했다. 공식 PyPI Wheel 7개의 SHA-256을 대조하고 해시 고정 목록으로 오프라인 설치했다. pip 업그레이드는 하지 않았다.
- 공식 Reference 5개 원본, Reference Manifest, 설계 원본 6개 Hash Manifest, 승인 V0.2 입출력 Schema를 확보했다.
- strict JSON/정수 검증, scope·evidence·문서 최신성·페이지 완전성 Guard, Principal과 Mock Adapter의 이중 Tool 제한을 구현했다.
- FIN-01~12, 인메모리 원자 claim/Receipt/replay/conflict/timeout/restart 차단과 후보 인계를 구현했다.
- 합성 fixture 4개와 고정 Manifest, CLI, 개발 회귀 테스트 및 기술 문서를 작성했다.
- 초기 실패: cursor 첫 페이지 별칭의 순환 분류, 승인본 수정 차단 진단 순서, RFC8785 상한 검사 테스트 진입점을 수정했다. 테스트 통과를 위해 금융 조건을 완화하지 않았다.
- 최종 개발 회귀: 52 Method PASS, 103 Subtest PASS, FAIL/ERROR/SKIP 0. 합산하지 않는다. 실행 시간 2.389초는 해당 실행 한 번의 runner 전체 측정치다.
- 환경 Smoke 3종과 개발 CLI 4종 성공. STEP 05의 73개 QA·Demo A~H 최종 인증은 미실행.
- 금융 업무 HTTP/DB/LLM transport, Runtime SQLite, 타 Agent 코드 수정, Git 변경 명령은 없다.

근거: [개발 회귀 v3](evidence/development-regression-20261207-v3.json), [환경](evidence/environment-20261207.json), [CLI](evidence/cli-development-20261207.json). 이전 개발 실행 증거를 덮어쓰지 않았다.

## 2026-12-07 — STEP 05 최종 검증

- Request Hash에 요청 문서 전체 tuple을 포함해 Hash 변조 Replay를 차단했다. 잘못된 문서 참조의 새 Handoff를 차단했다.
- 결과 적용 후 Timeout fault를 추가해 결과 유실·재호출 금지를 검증했다. 수신된 B34 오류 proof를 보존하며 직접 Dispatch는 계속 금지한다.
- 알려진 409 오류의 호출 원장을 FAILED_KNOWN으로 정정했다. 오류 Assertion 삭제나 공식 기대값 수정 없이 보강했다.
- 공식 요구사항 73개를 독립 Method로 매핑하고 모든 입력·관측·Assertion·호출 원장을 보존했다. 최종 고유 Method 125 PASS, Subtest 103 PASS, 공식 QA 73 PASS, FAIL/ERROR/SKIP 0.
- Demo A~H 및 D-ID/F-ID/G-ID PASS. 최초 Mock Mutation 4건, 동일 세션 4회 반복 추가 Mutation 0건. 실제 별도 프로세스 재시작과 5회 성능 측정 완료.
- 최종 문서, 보안 검토, 전체 파일별 Commit 후보, CT Drive 저장 인계를 정리했다. 실제 업무/DB/API/LLM 및 Git Stage/Commit/Push 0.

최종 근거: [final-03](evidence/step05/final-03/summary.json). 앞선 실행 증거는 보존하며 반복 수치를 합산하지 않는다. P0 기능 개발 Freeze, STEP 06 사용자 승인 대기.


## 2026.12.07 — Finance P0 Offline Release

상태: 게시 준비 / Reference Permission REVIEW_REQUIRED. 다음 구현·QA는 STEP05 final-03의 기존 결과이며 신규 Clone 실행 결과가 아니다.

- FIN-01~12 Offline 구현 및 Finance Input / Output Schema V0.2.
- 계약, 선금, 납품 및 인보이스 업무 검토, B30/B33 Mock Workflow.
- Backend 권위 금액, Payment Snapshot 및 Invoice Version 검증.
- In-memory Journal, Idempotency, Replay 및 재시작 Fail-closed.
- Human Approval Gate 및 PM / Verification / Frontend Handoff.
- 공식 QA 73/73 PASS, Test Method 125 PASS / Subtest 103 PASS.
- Offline Demo 8/8 및 추가 Subcase 3/3 PASS. Development Freeze 유지.
- 실제 Backend 및 Multi-Agent Integration NOT_TESTED.
- 이번 게시 준비: README 실행·인계 안내 보완, 기존 검증 Wheel 목록과 동일한 requirements.txt 작성. 기존 README/CHANGES 바이트는 release-v1.2 증거 폴더에 보존.
- 이번 재확인: Freeze 37개, 공식 Reference 5개, 보존 설계 6개, 기존 환경 핵심 파일 132개 Hash 일치 및 pip check 성공. 제품 코드는 변경하지 않았다.
- Reference 권한 확인 전 Stage/Commit/Push 중단. Local/Remote Clone NOT_TESTED. 권한 및 게시 완료를 선언하지 않는다.

### 2026.12.07 — Reference 내부 게시 승인 확인

김형석이 팀 자료의 내부 저장 승인 권한을 확인하고 공식 Backend Reference JSON 5개와 관련 Fixture·DTO·Schema·QA·기술 문서를 기존 TEAM HOPE Private Repository의 feature/ai-finance-agent Branch에 저장하도록 명시 승인했다. Reference STOP GATE를 해제했다. 외부 공개·제3자 재배포는 포함하지 않는다. 앞선 REVIEW_REQUIRED 기록은 승인 전 상태로 보존한다. Git/Clone 결과는 실행 후 별도 후속 기록에 남기며 이 Commit에서 미리 PASS로 기록하지 않는다.
