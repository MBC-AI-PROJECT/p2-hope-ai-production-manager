# V3.5 최종 Stage · Commit · Push 승인안

**준비 완료 / 실행 전.** 강신영님 Frontend 협의 완료를 사용자에게 확인했고, 준비된 최소 패치를 적용해 Build와 집중 브라우저 E2E를 마쳤다. 전체 7-Agent Live E2E는 REVIEW_REQUIRED다.

## 정확한 Git 대상

- Repository: `MBC-AI-PROJECT/p2-hope-ai-production-manager`
- Worktree: `14_MULTI_AGENT_INTEGRATION`
- Branch: `feature/ai-multi-agent-integration`
- 현재 HEAD: `f4f1d1108175e0438605cd47476539c2efd5c86f`
- Stage: [최종 allowlist](publish-candidate-files.txt)의 파일만. `git add .` / `git add -A` 금지.
- Commit: [COMMIT_MESSAGE_FINAL.txt](COMMIT_MESSAGE_FINAL.txt)의 제목·본문.
- 일반 Push: `origin HEAD:refs/heads/feature/ai-multi-agent-integration`
- Merge·Rebase·Reset·Force Push·Main 변경은 포함하지 않는다.

## 기존 37개 후보와 최종 변경 대조

[publication-delta.json](publication-delta.json)에 기존 37개 대비 추가/제외 파일을 기록했다. [publish-candidate-manifest.json](publish-candidate-manifest.json)의 hash가 승인할 내용 기준이다.

기존 37개는 유지한다. 기존 V3.2 Frontend 로컬 연결 파일, 적용된 Header/승인/Handoff 변경 및 Agent service.py, V3.5 실행 증거·최종 문서·보안 캡처 4장을 추가한다. service_final_readonly.py는 이미 37개에 포함돼 중복 계산하지 않는다. V3.4 patch 파일은 원래 검토 이력이며 제품 적용 여부는 V3.5 적용 JSON을 따른다.

이번 최소 적용은 Frontend 4개 + Agent 2개 파일이다. 기존 router/AgentLogPage/preflight proxy/scope의 로컬 변경을 포함한 최종 diff 전체를 allowlist로 검토한다. 기존 승인 입력 snapshot 2개는 HEAD에 추적되어 있다. 미추적 파일 전체를 자동 포함하지 않는다. COMMIT_MESSAGE_A/B_PENDING은 과거 초안이며 FINAL 메시지로 대체한다.

## 실제 검증

- Frontend Build exit 0: tsc -b, Vite 8.4.1, 2,293 modules.
- 적용 factory → result 직렬화 집중 검사 PASS. ASGI/MockTransport이며 실제 네트워크와 구분.
- 전용 Chrome에서 Reader Preflight 제목, INTEGRATION DEMO, B17 4,912,600원/draft, B21 기존 내부 승인 approved, 현재 run Handoff 확인.
- 같은 run의 HTTP GET 재조회에서 Verification PASS / Negotiator PREPARED_READ_ONLY / Finance CANDIDATE_ONLY, REVIEW_REQUIRED 확인. 프로젝트·견적·승인 객체가 보존 기준과 일치.
- Backend 8000 유지, 로컬 8010/5173만 재시작. 업무 쓰기·B20 실행 없음. 기존 캡처 6장 보존, 새 보안 캡처 4장.
- 전체 QA 및 이전 완료시험 반복 없음. [V3.5 최종 결과](../v35-closing/FINAL_RESULT.md) 참조.

## 제한 및 제외

PM은 integration_fixture로 fresh GET 이후 local snapshot replay를 수행한다. Verification PASS는 최신 B18 재실행 증명이 아니다. Negotiator/Finance는 준비·후보이며 고객 수락·계약·결제·청구 완료가 아니다. 영속 Run/Event와 Native 후속 live 실행이 미완료이므로 전체7-Agent Live E2E REVIEW_REQUIRED 유지.

Vite 프록시는 production dist 자체 기능이 아니다. 독립 Negotiator/Finance source checkout 의존을 유지한다. Main V0.16은 정적 비교이고 별도 환경245PASS를 현 환경 결과로 합산하지 않는다.

env/Token/DB, node_modules/venv/cache/dist, stdout/stderr, 사람 승인 실행 helper, 비보안 캡처, 임시 런처, 미검토 과거 원본은 제외한다. 원본 6개 캡처는 로컬 보존하며 **새 보안 PNG 4개만** 게시 후보에 포함한다. 17/18 전체 폴더 대신 선별 요약·최종 추가 문서만 게시한다.

## 한 번의 승인 요청

**위 allowlist만 Stage → 상세 메시지로 Commit → 지정 Integration branch에 일반 Push**를 한 번에 요청한다. 승인 전 index/HEAD/원격을 변경하지 않는다. 승인 후 Stage 목록과 diff를 대조한다. Push 거절/divergence 시 중단하며 강제 동기화하지 않는다.

성공 후 새 SHA·원격 일치·확인 가능한 CI 증거를 기록한다. 현재 새 commit이 없어 V3.5 원격 게시 성공을 주장하지 않는다. [Drive 대상·기존 GitHub 근거](../v35-closing/DRIVE_AND_GITHUB_HANDOVER.md)는 저장 계획이며 업로드 완료 기록이 아니다.

검증된 소스와 캡처를 발표 버전으로 고정한다. **15:00 DEVELOPMENT FREEZE** 이후 신규 기능·미검증 변경을 추가하지 않는다.


## V3.6 최종 추가 — 2026-12-08

목적: 승인된 FE-FIX-01~03 마감 및 공식 FE-R 매핑. 기존 6개 최소 패치와 미커밋 변경을 보존했고 추가 제품 수정은 없다. 원인/수정: Header route 매핑 누락, 문서/Approval 상태 혼용 및 run 응답 Projection 누락을 기존 패치로 해결했다. 실제 시험: 공식 FE-R PASS11, REVIEW_REQUIRED2(04/05 브라우저 오류 렌더링 미검증); 격리 proxy 오류2건 PASS, Lint exit0, 동일소스 Build PASS 재사용. 재현/Expected/Observed/Evidence는 FE_R01_13_FINAL.md에 기록했다. 기존 디자인·PRJ-001·견적v1/4,912,600원/hash/B20 및 기존6캡처 보존. 전체7-Agent live REVIEW_REQUIRED, 새 B18/업무 쓰기/유료LLM 없음. Runtime5173/8000/8010 유지. Stage/Commit/Push는 미실행, 별도 승인 대기.

최신 공식 시험표: [FE-R01~13](../v35-closing/FE_R01_13_FINAL.md). 승인 후 allowlist만 Stage → Staged Diff/비밀정보 재검토 → 아래 상세 메시지 Commit → 일반 Push → Local/Remote SHA 대조. Staged Diff는 아직 수행하지 않았다.


## V3.7 publication authorization — 2026-12-08

User approved exactly 68 allowlisted files for Stage, staged-diff review, one Commit and normal Push to feature/ai-multi-agent-integration. No product changes since V3.6. Manifest matched before authorized documentation/message update; hashes refreshed afterward. Detailed Conventional Commit message uses feat(integration). Main merge, force push, repeat commit, business writes and Drive publication are excluded. FE-R: 11 PASS / 2 REVIEW_REQUIRED; full seven-agent live business E2E REVIEW_REQUIRED. Publication outcome is recorded separately after the single commit to avoid a second commit.
