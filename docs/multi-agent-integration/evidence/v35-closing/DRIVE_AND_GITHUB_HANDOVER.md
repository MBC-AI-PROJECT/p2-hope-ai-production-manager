# 공식 Drive 저장 대상 및 GitHub 근거

현재 작업은 저장 대상과 근거 링크를 정리했다. **V3.5 Drive 업로드·Git Stage/Commit/Push는 아직 실행하지 않았다.**

## Drive 저장 계획

수업용 연결의 공식 프로젝트 루트 하위 폴더를 조회했다. 기존 파일의 삭제·덮어쓰기·권한 변경은 계획에 포함하지 않는다. 신규 V3.5 이름/스냅샷으로 저장할 대상이다.

| 자료 | 확인된 목적지 / 분류 | 저장할 파일 |
|---|---|---|
| 통합 마감·Agent Projection·게시 내역 | [05_AI_Agent_Automation](https://drive.google.com/drive/folders/176WTRJdEiRRdF3wf_7lM4pe7cdUI0Yrq) | V34_CLOSING_REPORT_20261208.md의 V3.5 추가본, FINAL_RESULT.md, 적용내역 JSON, PUBLICATION_PLAN.md, 최종 Commit Message |
| 시스템 QA | [17_SYSTEM_QA_TEST_CASES](https://drive.google.com/drive/folders/1QNHzBTN396QR46XNoe8VGtjP_kKB2RT3), 상위 07_테스트_검증 | P2_QA_V34_Latest_Summary_20261208.md/json의 V3.5 추가본, CHANGES 스냅샷, 실제 UI/HTTP 및 적용검증 JSON |
| Frontend 확인 화면 | [04_Frontend_UIUX](https://drive.google.com/drive/folders/1HfnZq5QyGdqhhBJzauz3Sq7aE4sF81Be) | 보안 처리된 새 PNG 4장 및 캡처 설명. 기존 PNG 6장과 별도 버전으로 보존 |
| 18번 예비발표 인계 | [09_PPT_최종제출](https://drive.google.com/drive/folders/1oYNG8zTbt-B41Ktf1XapzBqWu2BpKS8w) — 발표 자료 저장 후보 위치 | V34_PRESENTATION_HANDOVER.md의 V3.5 추가본, FINAL_RESULT.md, 새 캡처 4장. 전용 18번 Drive 하위 폴더는 이번 조회에서 확정하지 않았으며 임의 생성하지 않음 |

원본 `.env`, Token, DB, 비보안 캡처, 프로세스 stdout/stderr, 미검토 원본 로그는 제외한다. 저장 실행 시 목적지 및 실제 저장 결과를 별도로 확인해야 한다. 위 링크는 폴더 확인 근거이며 V3.5 파일이 이미 업로드됐다는 뜻이 아니다.

## GitHub 근거 링크

- [Main 검증 기준 commit](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/commit/4b09f114a77931dd5e5a3f3b1cda16464378aee1)
- [기존 Integration 게시 commit](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/commit/f4f1d1108175e0438605cd47476539c2efd5c86f)
- [PR #7](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/pull/7): MERGED는 중앙 Chat 독립 검증 전달 사항.
- [Main/Integration 비교](https://github.com/MBC-AI-PROJECT/p2-hope-ai-production-manager/compare/4b09f114a77931dd5e5a3f3b1cda16464378aee1...f4f1d1108175e0438605cd47476539c2efd5c86f): 기준 SHA 비교용 링크.
- Main CI #15 SUCCESS는 중앙 Chat 보고. 정확한 run URL은 전달받지 않아 추정 링크를 만들지 않았다.

기존 SHA는 로컬 Git 객체 및 중앙 전달 증거 기준이다. 이번 문서 정리에서 원격 최신 branch/CI를 반복 조회하지 않았다. 최종 새 commit/Push 증거 URL은 승인된 게시가 성공한 뒤 새 SHA로 기록한다. 현재는 새 commit이 없으므로 V3.5 원격 게시 링크를 만들지 않는다.
