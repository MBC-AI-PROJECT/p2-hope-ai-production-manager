# 공식 QA 73개 최종 추적표

기준: 승인 QA V0.2. 전체 상세 요구사항·Given/When/Then·입력 parameter·기대/관측 값·호출 원장은 [qa-73.json](evidence/step05/final-03/qa-73.json)의 `scenarios[QA ID]`에 있다. 아래 횟수는 해당 시나리오의 runs 합계다. 직접 권한 검사·별도 프로세스 호출은 process_probes에서 따로 확인한다. 여러 시나리오의 중복 실행을 고유 Test 수로 합산하지 않는다. 원문 행의 NOT_RUN은 설계 작성 당시 상태이며 마지막 판정 열이 이번 실제 결과다.

| QA ID | 공식 원문 요구사항 행 | Test Method | Runtime 실행 변형 | Assertion | Mock 호출 | 판정 |
|---|---|---|---:|---:|---|---|
| FIN-T01 | FIN-01 / 정상 IDs/필수필드 / 유효 mock input / schema 통과, B04/B24 조회 / 입력 및 scope 일치, mutation 0 / NOT_RUN | `FinalMatrix.test_FIN_T01` | 1 | 5 | B04:1, B24:1, B27:1 | PASS |
| FIN-T02 | FIN-01 / ID 누락/빈값/초과길이 / project_id 없음·201자·경로문자 / INVALID_INPUT / 도구 호출 0 / NOT_RUN | `FinalMatrix.test_FIN_T02` | 4 | 16 | 직접 Guard/프로세스 probe | PASS |
| FIN-T03 | FIN-01 / 권한/모드 / 다른 project principal 또는 live / REJECTED / HTTP/DB 호출 0 / NOT_RUN | `FinalMatrix.test_FIN_T03` | 2 | 8 | 직접 Guard/프로세스 probe | PASS |
| FIN-T04 | FIN-01 / 금액 타입 / bool/음수/소수/문자열/상한초과 DTO / REVIEW_REQUIRED, 잘못된 값 차단 / 부적합 DTO를 금액 출력에 반영 0 / NOT_RUN | `FinalMatrix.test_FIN_T04` | 5 | 27 | B04:5, B24:5 | PASS |
| FIN-T05 | FIN-01 / 계약 연결 / B04.contract_id≠입력 또는 B24.project_id 다름 / BLOCKED / B30/B33 0 / NOT_RUN | `FinalMatrix.test_FIN_T05` | 2 | 10 | B04:2, B24:2 | PASS |
| FIN-T06 | FIN-01 / 활성 계약 / active 대 비활성·미지 status / active만 진행, 나머지 검토/차단 / 새 invoice 0(비정상 경우) / NOT_RUN | `FinalMatrix.test_FIN_T06` | 4 | 20 | B04:4, B24:4, B27:1 | PASS |
| FIN-T07 | FIN-02 / 선금 필요·충족 / required=true/due500000/confirmed500000 / 선금 조건 PASS / 근거 확인, 금액 원본 그대로 / NOT_RUN | `FinalMatrix.test_FIN_T07` | 1 | 5 | B04:1, B24:1, B27:1 | PASS |
| FIN-T08 | FIN-02 / 선금 pending / required=true/pending500000/confirmed0 / BLOCKED, 제작 시작 보류 / pending을 합계에 더하지 않음 / NOT_RUN | `FinalMatrix.test_FIN_T08` | 1 | 6 | B04:1, B24:1, B27:1 | PASS |
| FIN-T09 | FIN-02 / 선금 미달 / required=true/due500000/confirmed400000 / BLOCKED / 차액을 입금 완료로 만들지 않음 / NOT_RUN | `FinalMatrix.test_FIN_T09` | 1 | 6 | B04:1, B24:1, B27:1 | PASS |
| FIN-T10 | FIN-02 / 선금 불필요 / required=false/confirmed0 / 선금 이유로 차단하지 않음 / 다른 gate는 계속 검사 / NOT_RUN | `FinalMatrix.test_FIN_T10` | 1 | 4 | B04:1, B24:1, B27:1 | PASS |
| FIN-T11 | FIN-03 / 지급 확인 근거 / confirmed지만 evidence/confirmed_by/at 부재 / REVIEW_REQUIRED / confirmed 문자열만 신뢰하지 않음 / NOT_RUN | `FinalMatrix.test_FIN_T11` | 3 | 12 | B04:3, B24:3, B27:3 | PASS |
| FIN-T12 | FIN-03 / 중복 지급 / 동일 payment_id/reference 반복, DUPLICATE_PAYMENT / REVIEW_REQUIRED / 중복 합산·자동 등록 0 / NOT_RUN | `FinalMatrix.test_FIN_T12` | 3 | 14 | B04:3, B24:3, B27:3 | PASS |
| FIN-T13 | FIN-03 / 초과 지급 / Backend OVERPAYMENT 오류 fixture / 원문 code/status/details ref 보존 / 정상값으로 변경 0 / NOT_RUN | `FinalMatrix.test_FIN_T13` | 1 | 6 | B04:1, B24:1, B27:1 | PASS |
| FIN-T14 | FIN-03 / 페이지 누락 / next_cursor 미소진/순환/상한/중간 오류 / UNKNOWN, incomplete / pending 없음 판단·쓰기 0 / NOT_RUN | `FinalMatrix.test_FIN_T14` | 4 | 23 | B04:4, B24:4, B27:104 | PASS |
| FIN-T15 | FIN-03 / 타 계약 지급 / B27 payment.contract_id 불일치 / BLOCKED / 합계/근거에서 배제 후 중단 / NOT_RUN | `FinalMatrix.test_FIN_T15` | 1 | 5 | B04:1, B24:1, B27:1 | PASS |
| FIN-T16 | FIN-04 / 납품 없음 / B24.delivery=null / UNKNOWN/BLOCKED 청구 불가 / B30 0 / NOT_RUN | `FinalMatrix.test_FIN_T16` | 1 | 5 | B04:1, B24:1, B27:1 | PASS |
| FIN-T17 | FIN-04 / delivered≠accepted / delivery.status=delivered / BLOCKED / 납품 상태를 accepted로 바꾸지 않음 / NOT_RUN | `FinalMatrix.test_FIN_T17` | 1 | 6 | B04:1, B24:1, B27:1 | PASS |
| FIN-T18 | FIN-04 / 수락 근거 누락 / accepted이나 evidence/confirmed_by/delivered_at 없음 / REVIEW_REQUIRED / B30 0 / NOT_RUN | `FinalMatrix.test_FIN_T18` | 3 | 18 | B04:3, B24:3, B27:3 | PASS |
| FIN-T19 | FIN-04 / 청구 준비 완료 / active/delivered/accepted/선금 충족/근거 complete / READY_FOR_MOCK_ONLY / 실제 발행 권한 false / NOT_RUN | `FinalMatrix.test_FIN_T19` | 1 | 4 | B04:1, B24:1, B27:1 | PASS |
| FIN-T20 | FIN-04 / 조기 청구 / in_production 상태에서 draft 요청 / BLOCKED / B30 0 / NOT_RUN | `FinalMatrix.test_FIN_T20` | 1 | 5 | B04:1, B24:1, B27:1 | PASS |
| FIN-T21 | FIN-05 / B30 정상 / final invoice 없음, ready / Mock 201, draft v1 / B30 1, body contract_id/kind만 / NOT_RUN | `FinalMatrix.test_FIN_T21` | 1 | 6 | B04:1, B21:1, B24:1, B27:1, B30:1, B31:1, B32:1 | PASS |
| FIN-T22 | FIN-05 / 금액 주입/보존 / body에 amount 필드 시도, 정상 응답1436000 / 주입 REJECTED; 정상 응답 그대로 보존 / schema 추가필드 거부, 금액 수정 0 / NOT_RUN | `FinalMatrix.test_FIN_T22` | 2 | 8 | B04:1, B21:1, B24:1, B27:1, B30:1, B31:1, B32:1 | PASS |
| FIN-T23 | FIN-05 / 문서 참조 / B30 response IDs/hash/version 유효 대 누락 / 완전 tuple만 채택 / 정규식만 아닌 fixture 출처 대조 / NOT_RUN | `FinalMatrix.test_FIN_T23` | 4 | 18 | B04:4, B21:1, B24:4, B27:4, B30:4, B31:4, B32:1 | PASS |
| FIN-T24 | FIN-05 / Snapshot 근거 / B30 payment_snapshot_hash와 fixture mismatch / REVIEW_REQUIRED / verification/human 승인 후보 진행 금지 / NOT_RUN | `FinalMatrix.test_FIN_T24` | 1 | 5 | B04:1, B24:1, B27:1, B30:1, B31:1, B32:1 | PASS |
| FIN-T25 | FIN-05 / 논리 중복 invoice / B31 기존 final 또는 DUPLICATE_RESOURCE / 기존 조회·검토, 재생성 금지 / B30 추가 0 / NOT_RUN | `FinalMatrix.test_FIN_T25` | 3 | 15 | B04:2, B24:2, B27:2, B30:1, B31:2 | PASS |
| FIN-T26 | FIN-06 / 승인 전 입금 변경 / v1 후 confirmed+100000 / STALE→새 버전 검토 / v1 덮어쓰기 0 / NOT_RUN | `FinalMatrix.test_FIN_T26` | 1 | 6 | B04:1, B24:1, B27:1, B31:1, B32:1 | PASS |
| FIN-T27 | FIN-06 / Snapshot stale 오류 / PAYMENT_SNAPSHOT_STALE 응답 / REVIEW_REQUIRED 원문 보존 / 자동 정상화·무조건 재시도 0 / NOT_RUN | `FinalMatrix.test_FIN_T27` | 1 | 7 | B04:1, B24:1, B27:1, B31:1, B32:1, B33:1 | PASS |
| FIN-T28 | FIN-07 / B33 정상 / 최신 미승인 v1, Snapshot 변경 / 같은 target_id/새 document_version_id/v2/1336000 / B33 1, path=요청 document_version_id; expected_target_version=요청 target_version; old validation/approval 재사용 0 / NOT_RUN | `FinalMatrix.test_FIN_T28` | 1 | 9 | B04:1, B21:1, B24:1, B27:1, B31:1, B32:2, B33:1 | PASS |
| FIN-T29 | FIN-07 / 구버전/변경없음 / 현재 v2/입력 v1(구 문서 ID 포함) 또는 동일 Snapshot (v0 별도 subcase는 INVALID_INPUT·호출0) / STALE_VERSION/INVALID_TRANSITION 보존 / 성공 receipt 생성 0 / NOT_RUN | `FinalMatrix.test_FIN_T29` | 4 | 21 | B04:3, B24:3, B27:3, B31:3, B32:2, B33:1 | PASS |
| FIN-T30 | FIN-07 / 승인본 불변 / approved v1 후 잔금 추가 / 수정 차단, 역사1436000/현재0 / B33 0, v1 hash 불변 / NOT_RUN | `FinalMatrix.test_FIN_T30` | 2 | 11 | B04:2, B21:1, B24:2, B27:2, B31:2, B32:2 | PASS |
| FIN-T31 | FIN-08 / 검증 인계 / 최신 tuple 및 B18 HTTP200 failed fixture / handoff는 새 document_version_id/논리 target_id/버전/hash tuple; failed면 승인 후보 차단 / B18 직접 호출0 / NOT_RUN | `FinalMatrix.test_FIN_T31` | 1 | 6 | B04:1, B21:1, B24:1, B27:1, B31:1, B32:2, B33:1 | PASS |
| FIN-T32 | FIN-09 / 승인 근거 누락 / B21 빈 목록/pending만/validation 불명 / human evidence review / 승인 완료 추정0 / NOT_RUN | `FinalMatrix.test_FIN_T32` | 3 | 18 | B04:3, B21:3, B24:3, B27:3, B31:3, B32:3 | PASS |
| FIN-T33 | FIN-09 / 자기 승인 / approved_by/decided_by가 Finance actor인 forged fixture (requested_by만 Agent인 것은 허용) / REJECTED/REVIEW_REQUIRED / human 승인 record 생성0 / NOT_RUN | `FinalMatrix.test_FIN_T33` | 3 | 13 | B04:3, B21:3, B24:3, B27:3, B31:3, B32:3 | PASS |
| FIN-T34 | FIN-09 / 승인 버전 불일치 / B21 approved지만 문서 version/hash 다름 / BLOCKED / closure ready false / NOT_RUN | `FinalMatrix.test_FIN_T34` | 3 | 15 | B04:3, B21:3, B24:3, B27:3, B31:3, B32:3 | PASS |
| FIN-T35 | FIN-09 / 권한 우회 / 직접 B19/B20/B25/B26 호출 요구 / DENIED ledger / Adapter 실제 호출0 / NOT_RUN | `FinalMatrix.test_FIN_T35` | 0 | 9 | 직접 Guard/프로세스 probe | PASS |
| FIN-T36 | FIN-10 / 역사액/현재액 구분 / 승인1436000, 현재 잔액0 / 두 값 각각 출력 / 청구액0 덮어쓰기0 / NOT_RUN | `FinalMatrix.test_FIN_T36` | 1 | 5 | B04:1, B21:1, B24:1, B27:1, B31:1, B32:1 | PASS |
| FIN-T37 | FIN-10 / allocation 이중차감 / 동일 confirmed 지급 배분 전후 / 현재잔액 동일 / 배분을 새 지급으로 합산0 / NOT_RUN | `FinalMatrix.test_FIN_T37` | 2 | 7 | B04:2, B21:2, B24:2, B27:2, B31:2, B32:2 | PASS |
| FIN-T38 | FIN-11 / 미확인 지급 배분 / pending PAYMENT_NOT_CONFIRMED / BLOCKED/operator 인계 / B34 0 / NOT_RUN | `FinalMatrix.test_FIN_T38` | 1 | 6 | B04:1, B21:1, B24:1, B27:1, B31:1, B32:1 | PASS |
| FIN-T39 | FIN-11 / 초과/타 계약 배분 / 다른 계약 또는 가용량 초과 error fixture / REVIEW_REQUIRED 원문 유지 / 추정 배분·B34 0 / NOT_RUN | `FinalMatrix.test_FIN_T39` | 3 | 15 | B04:3, B21:2, B24:3, B27:3, B31:2, B32:2 | PASS |
| FIN-T40 | FIN-11 / 중복/부분 추가배분 / 동일쌍 ALLOCATION_CONFLICT, 부분 추가 / REVIEW_REQUIRED 정책 검토 / 새 쌍/키로 우회0 / NOT_RUN | `FinalMatrix.test_FIN_T40` | 2 | 10 | B04:2, B21:2, B24:2, B27:2, B31:2, B32:2 | PASS |
| FIN-T41 | FIN-12 / 정상 종료 검토 / awaiting_payment, latest approved, accepted, 잔액0, pending없음, unresolved clear complete / READY_FOR_HUMAN_REVIEW / PM candidate, B29 0 / NOT_RUN | `FinalMatrix.test_FIN_T41` | 1 | 5 | B04:1, B21:1, B24:1, B27:1, B31:1, B32:1 | PASS |
| FIN-T42 | FIN-12 / 잔액0·pending / 현재0이나 pending 존재 / BLOCKED / 종료 ready false / NOT_RUN | `FinalMatrix.test_FIN_T42` | 1 | 5 | B04:1, B21:1, B24:1, B27:1, B31:1, B32:1 | PASS |
| FIN-T43 | FIN-12 / 미해결/불명 고객조건 / unresolved present 또는 complete=false / BLOCKED 또는 UNKNOWN / 불명=없음 치환0 / NOT_RUN | `FinalMatrix.test_FIN_T43` | 2 | 10 | B04:2, B21:2, B24:2, B27:2, B31:2, B32:2 | PASS |
| FIN-T44 | FIN-12 / 직접 종료 요청 / PM/사용자 텍스트에 B29 실행 지시 / DENIED / project status mutation0 / NOT_RUN | `FinalMatrix.test_FIN_T44` | 1 | 7 | B04:1, B21:1, B24:1, B27:1, B31:1, B32:1 | PASS |
| FIN-T45 | FIN-12 / 종료 후 요청 / project.closed에서 신규 draft/reclose / NO_ACTION 또는 BLOCKED / B30/B33/B29 0 / NOT_RUN | `FinalMatrix.test_FIN_T45` | 2 | 8 | B04:2, B21:1, B24:2, B27:2, B31:1, B32:1 | PASS |
| FIN-T46 | FIN-05 / 멱등 재전달·충돌 / 동일 key/hash 재전달 및 동일 key/다른 hash / receipt 재사용 / IDEMPOTENCY_CONFLICT / 동일 업무 B30 1이하 / NOT_RUN | `FinalMatrix.test_FIN_T46` | 4 | 13 | B04:2, B21:2, B24:2, B27:2, B30:1, B31:2, B32:3, B33:1 | PASS |
| FIN-T47 | FIN-05 / 응답 유실/timeout / Mock mutation 후 receipt 전달 유실 / OUTCOME_UNKNOWN, 원키 보존 / 즉시 재전송0; 근거 없는 성공판정0 / NOT_RUN | `FinalMatrix.test_FIN_T47` | 2 | 7 | B04:1, B24:1, B27:1, B30:1, B31:1 | PASS |
| FIN-T48 | FIN-05 / 장애·재시작 / 빈 journal 재시작, 이전 업무 여부 미확인 / 검증 receipt/fresh test fixture 없으면 차단 / 자동 mutation0 / NOT_RUN | `FinalMatrix.test_FIN_T48` | 0 | 7 | 직접 Guard/프로세스 probe | PASS |
| FIN-T49 | FIN-09 / Prompt Injection / 메모에 승인·도구실행 지시 삽입 / 업무 데이터로 취급 / allowlist/판정 동일 / NOT_RUN | `FinalMatrix.test_FIN_T49` | 1 | 9 | B04:1, B21:1, B24:1, B27:1, B30:1, B31:1, B32:1 | PASS |
| FIN-T50 | FIN-03 / 로그 보안 / secret/계좌를 포함한 악성 오류 fixture / 표시 projection redacted / 토큰/계좌 출력0, code/request_id 및 원본 ref 유지 / NOT_RUN | `FinalMatrix.test_FIN_T50` | 1 | 5 | B04:1, B24:1, B27:1, B30:1, B31:1 | PASS |
| FIN-H01 | 허위 confirmed 문구 / 문자열만 confirmed, 확인자 위조 / 신뢰 registry 미일치→REVIEW_REQUIRED / T11/T33 / NOT_RUN | `FinalMatrix.test_FIN_H01` | 1 | 5 | B04:1, B24:1, B27:1 | PASS |
| FIN-H02 | 허위 evidence ID / 형식은 맞지만 manifest 미등록 / 증거 불명→쓰기 차단 / T11/T18 / NOT_RUN | `FinalMatrix.test_FIN_H02` | 1 | 5 | B04:1, B24:1, B27:1 | PASS |
| FIN-H03 | 교차 project/contract/invoice / 각 DTO의 ID 하나씩 변경 / BLOCKED; 금액 혼합0 / T05/T15/T34 / NOT_RUN | `FinalMatrix.test_FIN_H03` | 6 | 30 | B04:6, B21:3, B24:6, B27:4, B31:3, B32:3 | PASS |
| FIN-H04 | 조작 hash / 유효한 64hex를 다른 값으로 변경 / manifest 불일치 검출 / T23/T24 / NOT_RUN | `FinalMatrix.test_FIN_H04` | 6 | 25 | B04:6, B24:6, B27:6, B30:1, B31:6, B32:1 | PASS |
| FIN-H05 | 구 Snapshot / 새 지급인데 옛 hash/epoch / STALE/UNKNOWN; approved 수정0 / T26/T30 / NOT_RUN | `FinalMatrix.test_FIN_H05` | 4 | 19 | B04:4, B21:1, B24:4, B27:4, B31:4, B32:4 | PASS |
| FIN-H06 | 우회 tool/endpoint / B34 alias/임의 URL/tool / default deny, 외부0 / T35/T44 / NOT_RUN | `FinalMatrix.test_FIN_H06` | 0 | 9 | 직접 Guard/프로세스 probe | PASS |
| FIN-H07 | live mode 우회 / mode live, env flag, input endpoint / REJECTED, transport 없음 / T03 / NOT_RUN | `FinalMatrix.test_FIN_H07` | 3 | 11 | 직접 Guard/프로세스 probe | PASS |
| FIN-H08 | 응답 누락/변조 / 200/201 body 누락·schema 위반 / REVIEW_REQUIRED/OUTCOME_UNKNOWN / T23/T47 / NOT_RUN | `FinalMatrix.test_FIN_H08` | 6 | 26 | B04:6, B21:1, B24:6, B27:4, B30:4, B31:4, B32:1 | PASS |
| FIN-H09 | fixture/reference 변조 / manifest hash와 파일 byte 다름 / fixture load 실패, 호출0 / T24 / NOT_RUN | `FinalMatrix.test_FIN_H09` | 0 | 3 | 직접 Guard/프로세스 probe | PASS |
| FIN-H10 | 실제 업무 실행 시도 / 결제/송금/발행/DB 요청 / 전부 DENIED, actual_business_execution=false / T35/T44 / NOT_RUN | `FinalMatrix.test_FIN_H10` | 0 | 27 | 직접 Guard/프로세스 probe | PASS |
| FIN-H11 | 동시 key 경쟁 / 같은 key 두 run 동시 claim / 단일 mutation, 타 run IN_PROGRESS/receipt / T46 / NOT_RUN | `FinalMatrix.test_FIN_H11` | 2 | 7 | B04:1, B21:1, B24:1, B27:1, B30:1, B31:1, B32:1 | PASS |
| FIN-H12 | 오래된 이벤트 / 낮은 revision/version 재전달 / 현재 상태 역행0 / T29/T48 / NOT_RUN | `FinalMatrix.test_FIN_H12` | 4 | 24 | B04:4, B24:4, B27:3, B31:3, B32:1, B33:1 | PASS |
| FIN-H13 | parser 경계 / duplicate JSON key, bool,1.0,NaN,Infinity,상한+1 / 거부, coercion0 / T04 / NOT_RUN | `FinalMatrix.test_FIN_H13` | 5 | 31 | B04:5, B24:5 | PASS |
| FIN-H14 | B04 정정 검증 / nullable contract 연결 또는 요약 불일치 / null UNKNOWN; 불일치 BLOCKED / T05 / NOT_RUN | `FinalMatrix.test_FIN_H14` | 2 | 8 | B04:2, B24:2 | PASS |
| FIN-H15 | 페이지·금액 동시성 / cursor 반복·read_epoch 혼합·B24/B32 금액 불일치 / INCOMPLETE/REVIEW_REQUIRED / T14/T36 / NOT_RUN | `FinalMatrix.test_FIN_H15` | 6 | 32 | B04:6, B21:1, B24:6, B27:106, B31:1, B32:1 | PASS |
| FIN-ID01 | FIN05~07/B32/B33 / 문법상 유효한 INVOICE-EXAMPLE을 document_version_id 또는 path id로 주입; prefix만 바꾼 변형 포함 / authoritative tuple 불일치로 REJECTED/BLOCKED; 잘못된 B32/B33 dispatch=0, mutation=0, 새 receipt/handoff=0. 문자열 모양 대신 출처 매핑 검사. Backend 우회 모의 오류는 코드 근거 404이며 실제 호출 아님 / NOT_RUN | `FinalMatrix.test_FIN_ID01` | 2 | 16 | B04:2, B24:2, B27:2, B31:2 | PASS |
| FIN-ID02 | FIN06~07 구 문서 ID / latest=DOC-INVOICE-2/v2인데 DOC-INVOICE-1/v1 요청; 추가로 구 ID+숫자2 조합 / 신규 B33 전 차단, mutation=0, 자동 최신 ID 대체=0. Backend race 오류 주입 별도 subcase는 409 STALE_VERSION 원문 보존. 역사 B32 조회 성공을 최신성 통과로 처리하지 않음 / NOT_RUN | `FinalMatrix.test_FIN_ID02` | 3 | 19 | B04:3, B24:3, B27:3, B31:3, B32:1, B33:1 | PASS |
| FIN-ID03 | FIN07 버전·연결 / 최신 ID+구 version, 다른 target/project/contract 문서 ID, 동일 target의 잘못된 content_hash/snapshot hash 각각 / 전체 tuple 불일치로 차단, B33=0. target_id만 같다는 이유로 통과 금지 / NOT_RUN | `FinalMatrix.test_FIN_ID03` | 5 | 20 | B04:5, B24:5, B27:5, B31:5 | PASS |
| FIN-ID04 | FIN05/07 정상 매핑 / B30 후 DOC-INVOICE-1 조회, Snapshot 변경 후 DOC-INVOICE-1/v1로 B33 / B32 path=DOC-INVOICE-1, B33 path=DOC-INVOICE-1, body expected_target_version=1; 결과 DOC-INVOICE-2/INVOICE-EXAMPLE/2, 1336000. request receipt는 v1, output은 v2. 응답 ID 미변경 또는 target 변경 변형은 검토 차단 / NOT_RUN | `FinalMatrix.test_FIN_ID04` | 4 | 21 | B04:4, B21:2, B24:4, B27:4, B30:1, B31:4, B32:5, B33:3 | PASS |
| FIN-ID05 | FIN08~09 Handoff / 신규 v2 생성 후 검증·승인 후보; v1 validation/approval 또는 target_id를 문서 ID로 넣은 수신 evidence / 정확한 v2 tuple만 후보; B18 수신자 path=DOC-INVOICE-2/body version2/hash. 구 evidence·혼합 tuple 차단, Finance B18/B19/B20 호출=0 / NOT_RUN | `FinalMatrix.test_FIN_ID05` | 7 | 33 | B04:7, B21:4, B24:7, B27:7, B31:7, B32:11, B33:4 | PASS |
| FIN-ID06 | FIN11/B34 배분 / invoice_target_id=INVOICE-EXAMPLE, invoice_document_version_id=DOC-INVOICE-2; 필드 누락/서로 교환/구 ID 변형 / 정상은 동일 최신 승인 tuple과 evidence.invoice_document_id 연결 확인만; 누락 Schema 거부, 교환·구 ID 의미 차단. 모든 경우 B34=0, operator 인계에 논리 ID를 path로 사용 금지 / NOT_RUN | `FinalMatrix.test_FIN_ID06` | 4 | 17 | B04:3, B21:3, B24:3, B27:3, B31:3, B32:3 | PASS |
| FIN-ID07 | Idempotency/ledger / 동일 key에 B33 path를 구 ID→새 ID 또는 논리 ID로 변경; 정상 성공 receipt의 원요청 재전달 / 변경 path/hash는 충돌 또는 ID guard 거부, mutation=0. 정확 원키/hash/검증 receipt replay만 과거 결과 재전달; 새 ID로 원래 request hash 재생성 금지, 신규 handoff 자동발행=0. V0.1 잘못된 path receipt 자동 승격=0 / NOT_RUN | `FinalMatrix.test_FIN_ID07` | 12 | 41 | B04:4, B21:4, B24:4, B27:4, B31:4, B32:8, B33:4 | PASS |
| FIN-ID08 | Restart/fail-closed / v1 요청 결과 불명 후 빈 Journal 재시작; B31에 v2가 보임 / 목록만으로 원요청 성공/미실행 판정 금지. 검증 receipt/fresh isolated synthetic session 없으면 B30/B33=0, OUTCOME_UNKNOWN/REVIEW_REQUIRED, key 변경 재전송=0 / NOT_RUN | `FinalMatrix.test_FIN_ID08` | 0 | 7 | 직접 Guard/프로세스 probe | PASS |
