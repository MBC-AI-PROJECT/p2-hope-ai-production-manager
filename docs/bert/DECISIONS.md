# DAY 06 decisions and review ledger

## 사용자 결정

- Worktree/Branch/공유 Git metadata 추가, 신규 venv/GPU 패키지/공개 pinned 모델 다운로드 승인.
- 기존 제품 코드, Integration 실행 환경, DB, 유료 API, Commit/Push/Merge 금지.
- 사람 검수 완료 전 학습 및 최종 평가 금지.
- 전체 데이터 210건, 6 labels, split 120/30/60, family 기반 분리.

## 구현 판단

1. 사용 가능한 Workspace Python 3.12.10을 Base로 선택. 사용자 프로필 Python fallback 불필요.
2. GPU 구성만 설치. 시각화 패키지 추가 불필요, numpy/sklearn로 수치 결과 기록.
3. Windows symlink 권한 실패를 일반 파일 pinned HTTPS 다운로드로 복구.
   가중치 중복 다운로드 및 Driver/Registry/전역 PATH 변경 없음.
4. 모델 WordPiece임을 확인하고 Mistral regex 수정은 false. fast/slow parity 검증으로 확인.
5. 학습 설정은 seed42/batch8/max128/10epochs/lr0.001. 검수 후 실행 시 메모리·수렴을
   관측해야 하며, 현재 이를 최적 설정이나 학습 성공으로 주장하지 않음.
6. Validation threshold는 accepted accuracy>=0.90, 관측된 위험 방향 오류0, 최대 coverage.
   후보 없음은 threshold=null로 전건 보류. 표본 크기가 작아 운영 기준으로 채택하지 않음.
7. Final Test는 내용 fingerprint별 봉인. 새 run 이름으로 재개방 불가. 평가가 중간에
   실패하면 봉인을 남겨 재검토 없이 반복 평가하지 않음. 절차상 제약이며 인증 장치 아님.
8. 제품 테스트는 DB/API 접근 가능성이 있고 제품 변경이 없어 실행하지 않음.
   독립 실험 전체 unittest, 실제 GPU/오프라인, 실패 경로만 실행.
9. Integration에서 동시 작업으로 보이는 변화가 발견됨. 자동 되돌리기 없이 before/after
   증거를 보존. 해당 폴더의 동일성 PASS를 주장하지 않음.

## 독립 코드 리뷰와 수정

requesting-code-review / executing-plans 스킬에 따라 읽기 전용 별도 리뷰를 수행했다.
리뷰 대상은 uncommitted 실험 코드이며 제품 코드와 기존 작업은 변경하지 않았다.

| 지적 | 처리 |
|---|---|
| 임의 검수자 이름 허용 | reviewer=김형석 검사, 다른 이름 실패 회귀 테스트 |
| provisional 분포만 검사 | human corrected labels에 분포/한영 균형 재검사 |
| 모델 캐시 변경 미탐지 | 로딩 전 pinned manifest의 파일 크기/SHA256 대조, provenance 포함 |
| 미완료 학습도 평가 가능 | 결과 저장 뒤 manifest와 COMPLETE hash 기록, 평가 전 검사 |
| run 이름으로 Test 재개방 | Test 내용별 exclusive 봉인 + 이후 학습 차단 |
| 잘못된 threshold를 추론 뒤 검증 | policy/range/finite 값을 Test 개방 전에 검사 |
| 누출 테스트가 언어 오류로 통과 | 올바른 언어 fixture + 정확한 오류 코드 + clean control |
| CSV가 로딩 중 변경될 수 있음 | 입력 전후 provenance 비교와 모델 로딩/학습 완료 시 재확인 |

수정 전 evidence/review-findings-red.txt에 해당 실패를 확인하고 수정했다.
최종 결과는 evidence/tests-final.txt 및 verification-summary.json에 기록한다.
별도 재리뷰는 하지 않았고 회귀 테스트와 전체 준비 검증으로 수정 확인했다.

리뷰에서 판단하지 않은 사항: 실제 학습·최종 성능, 의미상 번역 중복, 실제 사람 승인.
처리: 현재 실행 금지/사람 검수 범위로 유지하며 완료 주장하지 않는다.
보류한 코드 품질 지적은 없음. 전체 학습 루프·모델 저장/재로딩의 실운영 검증은 다음 단계다.

## 상태

환경 구축과 데이터/코드 준비 검증 완료. 학습·평가·과제 전체 완료는 아님.
사용자에게 이미 실행 승인된 개별 단계의 재승인을 요구하지 않았고 중간 commit도 하지 않았다.
