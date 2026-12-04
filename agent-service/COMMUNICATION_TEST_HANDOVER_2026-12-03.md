# Communication Agent 통합 인계서 — TEST Backend 후속본

2026-12-03 · 김형석 · AI-03 / AI-06 · REVIEW_REQUIRED

기존 인계서와 원본 코드의 기본 Fake+Mock 실행을 유지한다. Agent HEAD는9f082822bbcdd71665c4f7ede1c9c06d4cbe0fa4이며 이번 변경은 미커밋이다.
Backend TEST 전용 sibling worktree는 `p2-backend-test-6e2a092`, HEAD는6e2a09206e52d644e94633bf7590661cc103851e다.
그 안에 별도 `.venv`를 준비했고 고정 requirements 설치와 pip check가 통과했다.
기존 Backend9d59533의 worktree·가상환경·CSV 상태를 보존했다.

## 재개

현재 Agent 저장소 루트의 **로컬 PowerShell**에서 실행한다. 이 명령은 실제 TEST 준비·쓰기 승인 범위의 실행 명령이다.

```powershell
& '.\agent-service\.venv\Scripts\python.exe' -B '.\agent-service\run_real_test_backend.py' --backend-worktree '..\p2-backend-test-6e2a092' --enable-real-test-writes
```

숨김 입력 순서: 준비·감사용DB 비밀번호 → 공식 런처의DB 비밀번호/조회token/Agent token → Agent의동일조회token/동일Agent token.
두 토큰은 서로 다르고32자 이상이다. 채팅·명령행 인수·파일로 전달하지 않는다.
8000번 포트가 점유되어 있으면 종료하며 다른 서버를 중지하지 않는다.
runner는 자신이 시작한 공식 런처 프로세스 트리만 종료한다. 프로세스 강제 종료 시 런처의 finally가 실행되지 않을 수 있지만
해당 자식 프로세스 환경은 소멸하며 사용자 부모 PowerShell 환경은 변경하지 않는다.

중단·응답 유실 뒤 새 명령을 무작정 재실행하지 않는다. checkpoint는 메모리에만 있어 프로세스 종료 시 사라진다.
기존 public에 업무 기록이 생기면 공식 prepare_test가 재실행을 거부할 수 있다. report와 실제 DB를 읽기 전용으로 대조하여 팀 검토한다.
revision 초기화·기존 초안 삭제·새 멱등 키를 통한 중복 생성은 금지한다.

## 남은 협의와 한계

- 실제 C 검증 및 사용자 TEST public 상태는 비공개 입력 전 NOT_TESTED.
- seed와 이메일이 같으면 B07 skipped. 실제 변경 fixture는 Backend 담당자 승인 필요.
- Agent 경유 실제 B07 stale409는 미검증. 직접Backend 검증(A)과 혼동하지 않는다.
- 대화형 runner·Windows 프로세스/DB 연결 대조의 전체 실환경 실행은 미검증.
- 공식 Drive 문서 저장·최신 MASTER PLAN 저장 규칙 확인·팀 재현은 미완료.
- 기존 API Contract, Backend, FE, 다른 Agent 코드 및 Human Clarification 기능은 수정하지 않음.

[연동보고서](COMMUNICATION_REAL_TEST_BACKEND_2026-12-03.md), [테스트 보고서](COMMUNICATION_REAL_TEST_VALIDATION_2026-12-03.md),
[증거](COMMUNICATION_TEST_EVIDENCE_2026-12-03.md)를 함께 전달한다. 전체 DONE 아님.
