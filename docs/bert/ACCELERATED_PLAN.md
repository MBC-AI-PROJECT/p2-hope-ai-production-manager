# DAY 06 STEP 06–10 준비 계획

사용자 요청: 기존 환경/모델/210건을 재사용하고 검수 자료를 먼저 제공한다.
사람이 실제 검수한 행만 승인하며 학습은 별도 실행 승인 후 진행한다.
유료 API, Commit/Push/Merge, 제품 연결은 이번 단계에서 하지 않는다.

- [x] 6개 클래스별 210건 전체 HTML/Markdown 검수팩, 경계·누출 후보 우선 목록.
- [x] 원본 CSV 상태·해시 유지 증거; 사람이 편집할 원본 CSV 안내.
- [x] 검수·학습 승인 후 dataset manifest 고정 → 학습 → reload → final test → dashboard 묶음 실행기.
- [x] OpenAI 고정 요청 모델 후보의 LLM Only/Hybrid 실행기, 예상 호출수/비용, 기본 no-network.
- [x] 기존 Integration FAIL 파일 보존; log/reflog/변경 경로로 원인 범위 확인.
- [x] 신규 동작 및 기존 회귀 테스트, 문서·증거 기록. 초기48개 PASS 후 리뷰 결함4건의
  실패를 확인·수정하고 최종52개 PASS. 새 변경·실패 때문에 필요한 재검증만 수행.

범위: experiments/communication_bert, docs/bert, README/CHANGES만 수정.
선택: 별도 spreadsheet 설치 없이 기존 CSV는 그대로 두고 로컬 HTML/Markdown으로 검수.
비교: BERT Test 결과 이후 사전 고정 prompt로 LLM 60회, 그 응답을 Hybrid fallback에 재사용.
이는 paired cached-routing 비교이며 Hybrid 순차 end-to-end latency 실측과 구분한다.
최종 Test에 대한 prompt/threshold/model 튜닝 없음. 현재는 실행 준비만 한다.

읽기 전용 코드 리뷰에서 발견한 4건은 모두 수정했다: 유료 동시 실행 잠금,
승인된 요청 바이트 snapshot, Test 개방 전 동결 확인, 평가 완료 결과 해시 binding.
사람 검수/학습/API 실제 실행은 보류 상태이며 AI가 승인 기록을 작성하지 않았다.
