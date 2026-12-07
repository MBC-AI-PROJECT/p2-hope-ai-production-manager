# CT 공식 Drive 저장 인계 목록

2026-12-07 / 공식 계정 dominickim77@gmail.com. 이번 작업은 목록 작성까지이며 실제 업로드·Readback·버전 중복 확인은 수행하지 않았다.

AI Agent & Automation: https://drive.google.com/drive/folders/176WTRJdEiRRdF3wf_7lM4pe7cdUI0Yrq

Daily Development Log: https://drive.google.com/drive/folders/18EG1D3dT-0DH0BlkkevV0ur7fxtBg8se

CT는 저장 직전에 같은 파일명·버전 중복을 확인한다. 중복이면 원본을 덮어쓰지 않고 신규 버전을 제안한다. 저장 후 파일명·부모·MIME(text/markdown)·크기·SHA-256·본문 Readback을 검증한다. 링크된 JSON 원장은 로컬 보존하며 본 목록은 Markdown 문서 패키지다. 인덱스 자체는 순환 Hash를 피하기 위해 저장 목록에 포함하지 않았다.

| Local File Path | Official File Name | Version | SHA-256 | Bytes | Destination Folder | Purpose | Related Reference | Publication Status |
|---|---|---|---|---:|---|---|---|---|
| `agent-service/finance/ARCHITECTURE.md` | `P2_AI_Finance_ARCHITECTURE_김형석_20261207_v1.0.md` | v1.0 | de6f7238e9888e98ac25b366c24ebc1c42e9e542ba55716a0b537930011d77ed | 3410 | 176WTRJdEiRRdF3wf_7lM4pe7cdUI0Yrq | 모듈·Journal 설계 | SOURCE_REGISTER / final-03 | NOT_UPLOADED |
| `agent-service/finance/CHANGES.md` | `P2_AI_Finance_CHANGES_김형석_20261207_v1.0.md` | v1.0 | ad6f2136680e2a6b5b9b9ddf38a2c601465a0eab42635f8abcd17e0807897418 | 3176 | 176WTRJdEiRRdF3wf_7lM4pe7cdUI0Yrq | 누적 변경 기록 | SOURCE_REGISTER / final-03 | NOT_UPLOADED |
| `agent-service/finance/CONTRACT_BOUNDARIES.md` | `P2_AI_Finance_CONTRACT_BOUNDARIES_김형석_20261207_v1.0.md` | v1.0 | cec1ea8d36e7f0958ad0d4a576e95718701afbaac2b8a86aba22d8992fd27a1f | 2250 | 176WTRJdEiRRdF3wf_7lM4pe7cdUI0Yrq | Tool·금액·문서 ID 계약 | SOURCE_REGISTER / final-03 | NOT_UPLOADED |
| `agent-service/finance/DAILY_LOG.md` | `P2_DAILY_Finance_Agent_김형석_20261207_v1.0.md` | v1.0 | 452a1e7c5c4a31b26d88e24744eb1a15a049a385e0412f1eccefcc828e773ff9 | 1619 | 18EG1D3dT-0DH0BlkkevV0ur7fxtBg8se | 당일 개발일지 | SOURCE_REGISTER / final-03 | NOT_UPLOADED |
| `agent-service/finance/DEMO_GUIDE.md` | `P2_AI_Finance_DEMO_GUIDE_김형석_20261207_v1.0.md` | v1.0 | c15505197d59de9ac27c8b336e911f24252d9777863cade33eb5674da271b7f5 | 2615 | 176WTRJdEiRRdF3wf_7lM4pe7cdUI0Yrq | Demo 실행·관측·재현 | SOURCE_REGISTER / final-03 | NOT_UPLOADED |
| `agent-service/finance/DEVELOPMENT_REPORT.md` | `P2_AI_Finance_DEVELOPMENT_REPORT_김형석_20261207_v1.0.md` | v1.0 | dff427f1c2260eec0b86d58d3484d98820f4b58baf19c11b76cfbfdc420c424a | 9160 | 176WTRJdEiRRdF3wf_7lM4pe7cdUI0Yrq | STEP02~04 역사 기록 | SOURCE_REGISTER / final-03 | NOT_UPLOADED |
| `agent-service/finance/FINAL_DEVELOPMENT_REPORT.md` | `P2_AI_Finance_FINAL_DEVELOPMENT_REPORT_김형석_20261207_v1.0.md` | v1.0 | f4f30e845afd50cc782df17a82127c1d76b8b31a2d45cf74292e92d5271e1f29 | 8057 | 176WTRJdEiRRdF3wf_7lM4pe7cdUI0Yrq | 최종 통합 개발 보고 | SOURCE_REGISTER / final-03 | NOT_UPLOADED |
| `agent-service/finance/FINAL_QA_REPORT.md` | `P2_AI_Finance_FINAL_QA_REPORT_김형석_20261207_v1.0.md` | v1.0 | 76687b229e1abacb8616b04d3ec5a361ced8660bf05896a0ff29d99d8743c7bf | 3746 | 176WTRJdEiRRdF3wf_7lM4pe7cdUI0Yrq | 최종 QA 검증 결과 | SOURCE_REGISTER / final-03 | NOT_UPLOADED |
| `agent-service/finance/FUNCTIONAL_SPECIFICATION.md` | `P2_AI_Finance_FUNCTIONAL_SPECIFICATION_김형석_20261207_v1.0.md` | v1.0 | 6ba0f582c3e0068a1b633ed44ad0a719e9c9fde5d64abd5a20b4a4f4b65de7b9 | 3895 | 176WTRJdEiRRdF3wf_7lM4pe7cdUI0Yrq | FIN01~12 구현 추적 | SOURCE_REGISTER / final-03 | NOT_UPLOADED |
| `agent-service/finance/GIT_PREPARATION.md` | `P2_AI_Finance_GIT_PREPARATION_김형석_20261207_v1.0.md` | v1.0 | 64c88cdf85a91260a03effb7e0ed293fc85a84ce8c5af693143a921e2c728aa8 | 13748 | 176WTRJdEiRRdF3wf_7lM4pe7cdUI0Yrq | 전체 Commit 후보와 검토 대상 | SOURCE_REGISTER / final-03 | NOT_UPLOADED |
| `agent-service/finance/HANDOFF.md` | `P2_AI_Finance_HANDOFF_김형석_20261207_v1.0.md` | v1.0 | b885a2a2122f2fa07a2e2bfb9671d2d3c1a098f98e8699e1b47f7913f0f3afe7 | 5263 | 176WTRJdEiRRdF3wf_7lM4pe7cdUI0Yrq | PM·Verification·Frontend 통합 인계 | SOURCE_REGISTER / final-03 | NOT_UPLOADED |
| `agent-service/finance/PERFORMANCE_BASELINE.md` | `P2_AI_Finance_PERFORMANCE_BASELINE_김형석_20261207_v1.0.md` | v1.0 | e7ede666d1df613f15426d906ce25616c94548e44160845154390b8832731b6f | 2086 | 176WTRJdEiRRdF3wf_7lM4pe7cdUI0Yrq | 5회 성능 측정 | SOURCE_REGISTER / final-03 | NOT_UPLOADED |
| `agent-service/finance/QA_MATRIX.md` | `P2_AI_Finance_QA_MATRIX_김형석_20261207_v1.0.md` | v1.0 | 9597100e4e4b99e45b555347bb593d2b5214e5dca97ba767c2699130371956bb | 19237 | 176WTRJdEiRRdF3wf_7lM4pe7cdUI0Yrq | 공식 73개 개별 요구사항·판정 | SOURCE_REGISTER / final-03 | NOT_UPLOADED |
| `agent-service/finance/README.md` | `P2_AI_Finance_README_김형석_20261207_v1.0.md` | v1.0 | c0a762a646c7ef975e7b86920410c137330fabee87bab2122e392a4416046cc0 | 4200 | 176WTRJdEiRRdF3wf_7lM4pe7cdUI0Yrq | 실행 및 문서 인덱스 | SOURCE_REGISTER / final-03 | NOT_UPLOADED |
| `agent-service/finance/SECURITY_REVIEW.md` | `P2_AI_Finance_SECURITY_REVIEW_김형석_20261207_v1.0.md` | v1.0 | 8832eddccc610aae6eb708259276c67de37404608fa4f64246e00d950d0a0b62 | 4084 | 176WTRJdEiRRdF3wf_7lM4pe7cdUI0Yrq | 보안 및 환경 보존 | SOURCE_REGISTER / final-03 | NOT_UPLOADED |
| `agent-service/finance/SOURCE_REGISTER.md` | `P2_AI_Finance_SOURCE_REGISTER_김형석_20261207_v1.0.md` | v1.0 | 4d8c4e56ca59ee3b881ce585792acb974b72697920cb352aaffee9d3f6de5e42 | 4328 | 176WTRJdEiRRdF3wf_7lM4pe7cdUI0Yrq | 공식 출처·Hash·서명 기록 | SOURCE_REGISTER / final-03 | NOT_UPLOADED |
