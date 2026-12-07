# Offline CLI 및 Demo 실행 안내

Worktree 루트 PowerShell에서 기존 전용 Python을 사용한다. 추가 설치·환경 변경·네트워크가 필요 없다.
명령은 모두 로컬 합성 입력과 SQLite를 사용한다. 아래 DB는 `.local` 안의 새 파일로 지정한다.

```powershell
& ./agent-service/.venv/Scripts/python.exe -B agent-service/negotiator/tools/negotiator_cli.py --db agent-service/negotiator/.local/demo.sqlite3 demo all
& ./agent-service/.venv/Scripts/python.exe -B agent-service/negotiator/tools/negotiator_cli.py --db agent-service/negotiator/.local/demo.sqlite3 demo A
& ./agent-service/.venv/Scripts/python.exe -B agent-service/negotiator/tools/run_step02c_tests.py
```

전체 Demo는 A/B/C/D1/D2/E/F/G/H 9개 독립 프로젝트다. D는 제한 수정과 무제한 수정의 두 경우다.
재실행은 기존 분석·Review·Handoff·Mock receipt를 재사용한다. `demo H`는 NEG_STALE_RESPONSE 차단이 기대 결과다.
각 결과에 실제 분석·변경·영향·전략·Review·최종 제안·Mock·현재 상태가 포함된다. 완성 결과 재생으로 대체하지 않는다.

아래 표의 명령 인수 앞에 동일한 `python -B .../negotiator_cli.py --db <DB>`를 붙인다.

| 기능 | 명령 인수 |
|---|---|
| JSON 입력 분석 | `analyze --input agent-service/negotiator/demo/A.input.json` |
| 현재 분석을 교체하는 새 분석 | `analyze --input <새 입력> --expected-current <현재 Analysis ID>` |
| 분석 원본 | `analysis AN1-A` |
| 불변 Proposal | `proposal AN1-A` |
| 외부 합성 검토 제출 | `review --file agent-service/negotiator/demo/A.review.json --key RK-A --expected-current AN1-A` |
| 현재 상태 | `current SYNTH-A` |
| 최종 제안 확정 | `finalize AN1-A --key HK-A --subject-hash <proposal 조회의 subject_hash>` |
| 현재 유효한 제안 조회 | `handoff AN1-A` |
| 과거 제안 이력 | `history SYNTH-A` |
| Mock 수신 | `offer AN1-A` |
| Mock 장애 모사 | `offer AN1-A --fault timeout` 또는 `error`, `unknown` |
| 실행 Trace | `trace SYNTH-A` |

Mock 장애를 receipt 생성 이전부터 보려면 새 DB로 analyze/review/finalize까지만 실행한 뒤 offer한다.
unknown 이후 동일 offer는 duplicate를 반환한다. timeout/error는 실제 외부 API 장애가 아닌 로컬 모사다.
JSON 입력은 request/context/run_context 묶음이다. 중복 JSON key, 비정상 숫자, 크기·깊이 제한을 엄격히 검사한다.
기본 신뢰 설정은 demo/config.json이다. 별도 합성 설정은 **명령 앞 옵션** `--config <파일>`로 지정한다.
Review 입력 자체를 신뢰 설정으로 사용하지 않는다. config에 고정되지 않은 합성 Review는 거부한다.
CLI가 검토를 만들거나 사람을 인증하지 않는다. demo/*.review.json은 명시적인 합성 사람 검토 Fixture다.
`build_demo_fixtures.py`는 개발용 작성기이며 CLI가 호출하지 않는다. 기존 Fixture 존재 시 덮어쓰지 않고 중단한다.

stdout은 한국어 summary를 포함한 JSON이다. 정상 조회/확정/중복/기대 Demo는 종료 코드 0,
blocked/review_required/unknown/error/timeout은 2다. 무결성 오류를 빈 정상 제안으로 표시하지 않는다.
분석 원본의 handoff=null은 정상이다. 현재 결과는 반드시 current/handoff로 따로 조회한다.
운영 승인·계약 확정·가격 적용·실제 발송 명령은 없다.

테스트 runner는 시각별 신규 evidence를 만든다. `--output`으로 기존 경로를 지정하면 중단한다.
최종 검증 명령과 결과는 step02c_final_report.md 및 evidence/step02c_results_20261207_final.json을 참조한다.
