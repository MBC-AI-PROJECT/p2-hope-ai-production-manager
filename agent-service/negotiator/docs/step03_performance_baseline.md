# STEP03 Performance Baseline

실제 perf_counter wall time이며 Python 프로세스 시작·입출력·JSON 직렬화·SQLite를 포함한다. 각 개별 Scenario는 새 DB의 1회 표본이다.
회귀 검증과 일부 실행 시간이 겹친 개발 환경의 관측치다. 통제된 부하 시험·서비스 SLA·순수 엔진 시간으로 해석하지 않는다.

| Scenario | 처리 시간(초) |
|---|---:|
| A | 1.378667 |
| B | 1.277444 |
| C | 1.135945 |
| D1 | 0.952396 |
| D2 | 0.983755 |
| E | 0.950666 |
| F | 0.891752 |
| G | 0.878941 |
| H | 0.749582 |

전체 Demo 최초 2.974051초, 재실행 2.721985초.
각 전체 Demo에서 성공 분석/제안8개, 의도적 구버전 차단1개. 최초 Mock 8회/receipt8개, 재실행 누적16회/receipt8개.
정상 분석8개 모두 사람 검토가 필요한 pending을 거친다. 합성 검토를 공급한 실행 시간이며 실제 사람의 검토 시간은 측정하지 않았다.
Live LLM 호출 0건이며 이 실행에서 유료 모델 호출을 하지 않았다. 계정 청구 내역을 조회한 비용 감사는 아니다.
수동 업무와 비교하지 않았으므로 시간 절감률·생산성 향상률은 산정하지 않는다.
원시 측정: `../evidence/step03_business_qa_20261207_final.json`의 cli_reproduction.scenario_wall_seconds 및 commands.seconds.
