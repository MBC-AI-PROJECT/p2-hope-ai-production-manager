# 김형석 Label Review 안내

대상: `experiments/communication_bert/data/label_review.csv` 전체 210건.
모든 데이터는 AI가 작성한 합성이며 정답은 provisional이다. 실제 고객·계약서·견적서·인보이스를 가져오지 않았다.

## 작업 순서

1. CSV를 UTF-8로 열고 scenario_family_id 및 edge_case로 묶어 문맥과 경계를 검토한다.
2. 모든 행에서 text, provisional label, rationale를 읽는다. 번역·표현만 다른 행이
   다른 split에 들어 있으면 review_notes에 남기고 승인하지 않는다.
3. 확정할 수 있는 행만 review_status=`approved`, approved_label=확정 라벨,
   reviewer=`김형석`, reviewed_at=실제 검수 시각(예: `2026-12-08T18:30:00+09:00`)을 입력한다.
   예시 시각을 그대로 복사하지 않는다. 검수 의견은 review_notes에 남긴다.
4. 모호하거나 잘못된 문장은 pending 또는 needs_revision으로 두고 이유를 기록한다.
   모든 210건이 approved가 되기 전에는 학습·최종 평가가 차단된다.
5. text/label/split/family/source_sha256 등 원본 열은 CSV에서 수정하지 않는다.
   라벨 정정은 approved_label에만 입력한다. 원문 수정이 필요하면 source와 export를
   갱신하고 해당 정답을 다시 검수해야 한다.
6. 확정 라벨 적용 후 클래스별 20/5/10와 한영 균형을 다시 검사한다. 정정으로 깨지면
   REBALANCE_REQUIRED로 막히며, 목표 수를 맞추려고 틀린 라벨을 승인해서는 안 된다.
   새 합성 문장을 보완한 후 split/가족/검수를 함께 갱신한다.

검수 CSV는 전체 원본 필드와 원본 SHA256으로 묶여 있다. 누락, 중복 ID, 오래된 데이터,
변경된 원문 열, 잘못된 라벨, 검수자 이름 불일치, timezone 없는 시각은 거절한다.
이는 자기기입 기록이며 실제 신원 인증이나 전자서명을 대신하지 않는다.

## 라벨 기준

| 라벨 | 잠정 판정 기준 |
|---|---|
| question | 기존 제안의 정보·설명을 묻는 응답. 단순 질문이 수락을 뜻하지 않음 |
| unclear | 수신 확인, 검토 중, 모호한 반응, 입장 미확정 |
| revision_requested | 구체적 수정 요구. 수정 충족 시 수락 약속까지는 없음 |
| conditional_acceptance | 특정 조건이 충족되어야 수락. 현재의 최종 수락으로 처리 금지 |
| explicit_acceptance | 현재 제안에 대한 명확하고 무조건적인 수락 |
| rejected | 제안의 채택·진행을 명시적으로 거절 |

`no_response`는 메시지 부재 사건이므로 텍스트 학습 라벨이 아니다.
신규 제작 문의도 Task A 밖이며 별도 scope 테스트로 다룬다.

## 복합 의도와 경계

- "좋아 보이는데, 언제 가능한가요? 답을 듣고 결정" → question 후보.
- "좋네요. 내부에서 논의해 볼게요" → unclear 후보.
- "수정안을 보내 주세요. 다시 검토할게요" → revision_requested 후보.
- "수정해 주면 수락하겠습니다" → conditional_acceptance 후보.
- "승인합니다. 운송장 번호도 알려 주세요. 승인 조건은 아닙니다" → explicit_acceptance 후보.
- 칭찬과 거절이 함께 있으면 최종 의사결정인 rejected 후보.

이 기준과 각 행의 AI rationale도 검수 대상이다. 둘 이상의 해석이 가능하면 억지로 승인하지 않는다.
Test 문장을 보며 모델/threshold를 고치지 않는다. 사람은 의미·정답 품질만 검수하고,
모델 선택 담당자는 train/validation 결과만 사용한다.

## 자동 품질 검사 한계

35개 family를 20/5/10 가족으로 먼저 분리했다. 각각 6개 intent를 가지므로
특정 scenario가 한 라벨만 나타내지 않는다. 자동 번역쌍은 생성하지 않았으며
translation_group_id는 비어 있다. 추후 번역쌍을 추가하면 같은 family/split과 group ID로 관리한다.

NFKC+문자 정규화 중복, 동일 언어 SequenceMatcher>=0.88, 단어 Jaccard>=0.80
(최소 5단어)인 split 간 후보를 차단한다. family 및 알려진 translation group 교차도 차단한다.
다국어 의미상 번역·가까운 바꿔쓰기 누출의 부재를 자동 검사만으로 보장할 수는 없다.
현재 210건은 구조적·어휘적 검사 PASS이며 의미상 검토는 사람에게 남아 있다.
