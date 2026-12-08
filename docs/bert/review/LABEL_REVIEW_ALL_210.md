# 전체 210건 Label Review — 김형석 검수용

기존 원문과 provisional Label을 그대로 표시합니다. 이 자료는 AI의 사람 검수 완료 선언이 아닙니다.
우선순위: P0 누출 의심 후보 → P1 승인/수정 경계 → P2 나머지. 모든 210건을 확인해야 합니다.
의심 후보는 실제 중복 확정이 아닙니다. 동일한 의도 구조가 같은 시나리오/번역 재사용인지 구별해 주세요.
원본 label_review.csv의 review_status/approved_label/reviewer/reviewed_at/review_notes만 실제 검수 후 작성합니다.

## 우선 검토 후보

### PAIR-001 — AI_semantic_suspicion
긍정/수신 확인 뒤 결정을 유보하는 한영 표현. 주제는 다르지만 결정 구조가 유사함.
- BERT-A-09-2 | unclear | train | en | sf_cast: The shortlist seems promising, although one colleague disagrees. We received it, but it is too early to call it either way.
- BERT-A-24-2 | unclear | validation | ko | sf_live_captions: 실시간 자막 방식은 알겠습니다. 가능성을 열어 두고 검토할게요.

### PAIR-002 — AI_semantic_suspicion
자료를 확인했으나 답변을 보류하는 한영 unclear 표현.
- BERT-A-17-2 | unclear | train | en | sf_interview: The interview outline is useful background. We will come back with a decision.
- BERT-A-27-2 | unclear | test | en | sf_immersive_360: The immersive concept is intriguing, though we have not reached an answer.

### PAIR-003 — AI_semantic_suspicion
대상을 이해했으나 좋고 나쁨/채택 판단을 못한 한국어 표현.
- BERT-A-18-2 | unclear | train | ko | sf_script: 대본은 읽었습니다. 좋은 부분도 있는데 지금 답을 드리기는 어렵네요.
- BERT-A-34-2 | unclear | test | ko | sf_miniature_sets: 미니어처 세트 아이디어는 이해했습니다. 좋다 나쁘다 결론을 내리지는 못했어요.

### PAIR-004 — AI_semantic_suspicion
변경 요청 후 재검토: 조건부 수락 약속이 있는지 확인.
- BERT-A-10-3 | revision_requested | train | en | sf_revision_rounds: Rewrite the editing terms to show the deadline for each feedback round.
- BERT-A-24-3 | revision_requested | validation | en | sf_live_captions: The live caption approach is useful. Change the layout to two lines and increase its contrast, then send the revision for another review.

### PAIR-005 — AI_semantic_suspicion
사용 권한 확보를 전제로 하는 조건부 승인. 음악/자료화면의 시나리오 차이 검토.
- BERT-A-03-4 | conditional_acceptance | train | en | sf_music: If worldwide music rights are included at this price, you have our approval.
- BERT-A-25-4 | conditional_acceptance | validation | en | sf_archival_material: If written clearance for the archive clips is supplied, we accept the proposed edit.

### PAIR-006 — AI_semantic_suspicion
명시적 수락 뒤 부수적 질문/전달 요청. 영한 의미 구조가 가깝지만 질문 대상은 다름.
- BERT-A-04-5 | explicit_acceptance | train | en | sf_subtitles: I accept the subtitle specification and its quoted cost without changes. Please tell me who will coordinate delivery; that does not affect my acceptance.
- BERT-A-35-5 | explicit_acceptance | test | ko | sf_physical_delivery: 저장 매체 납품 조건을 모두 수락합니다. 운송장 번호를 나중에 알려 주세요. 번호 안내 여부와 무관하게 현재 제안은 승인한 것입니다.

### PAIR-007 — AI_semantic_suspicion
방향에 긍정적이지만 추가 조건 충족 전 최종 승인 아님.
- BERT-A-10-4 | conditional_acceptance | train | ko | sf_revision_rounds: 편집 방향에는 동의해요. 다만 수정 가능 횟수가 세 번으로 늘어나는 조건이 충족되어야 현재 제안을 받아들이겠습니다.
- BERT-A-21-4 | conditional_acceptance | validation | en | sf_data_visualization: The visual style is approved in principle, but the sequence is accepted only once a source credit is included on every graph.

### PAIR-008 — AI_semantic_suspicion
조건을 수용하지 않고 제안을 종료하는 한영 거절 표현.
- BERT-A-13-6 | rejected | train | en | sf_payment_schedule: We cannot accept these payment terms and decline the offer entirely.
- BERT-A-24-6 | rejected | validation | ko | sf_live_captions: 실시간 자막 운영안에는 동의하지 않습니다. 이 제안은 종료해 주세요.

### PAIR-009 — AI_semantic_suspicion
제안된 배치/구성을 그대로 승인하는 한영 표현.
- BERT-A-15-5 | explicit_acceptance | train | ko | sf_logo_placement: 로고 위치와 크기 모두 검토를 마쳤습니다. 제안한 배치로 진행해 주세요.
- BERT-A-29-5 | explicit_acceptance | test | ko | sf_stream_redundancy: 주 송출과 예비 송출 구성 모두 제안된 내용으로 승인합니다.

### PAIR-010 — AI_semantic_suspicion
조건/절차를 요구하면서 승인 의사를 밝히는 영문. 범위와 선행조건 차이 확인.
- BERT-A-17-4 | conditional_acceptance | train | en | sf_interview: We approve the interview plan if the speaker can review the questions in advance.
- BERT-A-31-4 | conditional_acceptance | test | en | sf_child_privacy: Please add a guardian-permission register. Only if those permissions are documented will we accept the filming proposal; this is not a go-ahead yet.

### PAIR-011 — AI_semantic_suspicion
별도 버전 제공 시 수락하는 한국어 문형. 해설/수어의 분리가 충분한지 검토.
- BERT-A-20-4 | conditional_acceptance | train | ko | sf_audio_description: 별도 해설 음성 파일까지 제공한다면 접근성 패키지를 수락합니다.
- BERT-A-28-4 | conditional_acceptance | test | ko | sf_sign_interpreter: 수어 통역 화면을 별도 버전으로도 받을 수 있다면 제안을 승인합니다.

### PAIR-012 — AI_semantic_suspicion
대상 자료를 확인했지만 결론이 없는 한영 반응.
- BERT-A-08-2 | unclear | train | ko | sf_location: 장소 사진은 잘 받았습니다. 여기서 찍으면 어떨지 상상 중이에요.
- BERT-A-33-2 | unclear | test | en | sf_food_styling: The food styling boards are helpful, but our response is still undecided.

## question — 35건

| ID | 우선 | 언어 | Split | scenario_family_id | 전체 문장 | 예상 Label | 상태 |
|---|---|---|---|---|---|---|---|
| BERT-A-26-1 | P2 | en | test | sf_drone | Which weather limits would cause the proposed aerial shoot to be postponed? | question | pending |
| BERT-A-28-1 | P2 | en | test | sf_sign_interpreter | Will the sign-language interpreter appear throughout or only in selected sections? | question | pending |
| BERT-A-30-1 | P2 | en | test | sf_generated_asset_disclosure | Where would the proposed film disclose that some backgrounds are AI-generated? | question | pending |
| BERT-A-32-1 | P2 | en | test | sf_museum_projection | What surface dimensions were used to calculate the projection mapping estimate? | question | pending |
| BERT-A-34-1 | P2 | en | test | sf_miniature_sets | Is the miniature set kept after filming, and who would store it? | question | pending |
| BERT-A-02-1 | P2 | en | train | sf_runtime | Does the quoted running time include the opening and end credits? | question | pending |
| BERT-A-04-1 | P2 | en | train | sf_subtitles | How many subtitle languages are covered by the estimate? | question | pending |
| BERT-A-06-1 | P2 | en | train | sf_voice | Can we hear a voice sample before choosing from the proposed narrators? | question | pending |
| BERT-A-08-1 | P2 | en | train | sf_location | Is the location permit included, or would we arrange it separately? | question | pending |
| BERT-A-10-1 | P2 | en | train | sf_revision_rounds | What counts as one revision round under the proposed editing terms? | question | pending |
| BERT-A-12-1 | P2 | en | train | sf_usage_rights | Does the usage period start at delivery or at the first public release? | question | pending |
| BERT-A-14-1 | P2 | en | train | sf_animation | Will the proposed animation use custom illustrations or stock elements? | question | pending |
| BERT-A-16-1 | P2 | en | train | sf_product_shots | How many close-up product shots does this shot list allow for? | question | pending |
| BERT-A-18-1 | P2 | en | train | sf_script | Which version of the script is the estimate based on? | question | pending |
| BERT-A-20-1 | P2 | en | train | sf_audio_description | Is audio description delivered as a separate track in this accessibility offer? | question | pending |
| BERT-A-22-1 | P2 | en | validation | sf_stop_motion | How many stop-motion frames are planned for each second of the sequence? | question | pending |
| BERT-A-24-1 | P2 | en | validation | sf_live_captions | Who checks caption errors during the proposed live captioning session? | question | pending |
| BERT-A-27-1 | P2 | ko | test | sf_immersive_360 | 360도 영상에서 연결 부위가 보이지 않도록 처리하는 작업도 포함인가요? | question | pending |
| BERT-A-29-1 | P2 | ko | test | sf_stream_redundancy | 주 회선이 끊기면 예비 송출로 넘어가는 데 얼마나 걸립니까? | question | pending |
| BERT-A-31-1 | P2 | ko | test | sf_child_privacy | 어린이 얼굴을 식별할 수 없게 처리하는 범위가 어디까지인가요? | question | pending |
| BERT-A-33-1 | P2 | ko | test | sf_food_styling | 음식 촬영에서 실제 식재료와 모형은 어떻게 구분해 사용할 계획인가요? | question | pending |
| BERT-A-35-1 | P2 | ko | test | sf_physical_delivery | 저장 매체 납품 시 파일 검증 결과도 함께 받을 수 있습니까? | question | pending |
| BERT-A-01-1 | P2 | ko | train | sf_schedule | 전체 흐름은 좋아 보입니다. 다만 촬영일은 확정된 날짜인가요, 조정 가능한 날짜인가요? 답을 듣고 결정하겠습니다. | question | pending |
| BERT-A-03-1 | P2 | ko | train | sf_music | 배경음악 사용료에 온라인 광고 집행 권한도 들어 있나요? | question | pending |
| BERT-A-05-1 | P2 | ko | train | sf_aspect_ratio | 세로형 버전은 가로형을 잘라 만드는 방식인가요, 별도로 편집하나요? | question | pending |
| BERT-A-07-1 | P2 | ko | train | sf_color | 색보정 견적에는 장면별 색상 일치 작업도 포함되어 있습니까? | question | pending |
| BERT-A-09-1 | P2 | ko | train | sf_cast | 출연자 견적의 촬영 시간에는 대기 시간도 포함되는지 궁금합니다. | question | pending |
| BERT-A-11-1 | P2 | ko | train | sf_delivery_files | 최종 전달 목록에 편집 프로젝트 파일도 포함되나요? | question | pending |
| BERT-A-13-1 | P2 | ko | train | sf_payment_schedule | 제안된 지급 일정에서 두 번째 지급 시점은 어떤 산출물 기준인가요? | question | pending |
| BERT-A-15-1 | P2 | ko | train | sf_logo_placement | 로고 노출 시간은 제안서의 어느 항목에서 확인할 수 있을까요? | question | pending |
| BERT-A-17-1 | P2 | ko | train | sf_interview | 인터뷰 질문지는 촬영 며칠 전에 받을 수 있나요? | question | pending |
| BERT-A-19-1 | P2 | ko | train | sf_storyboard | 스토리보드의 점선 화살표는 카메라 이동을 뜻하나요? | question | pending |
| BERT-A-21-1 | P2 | ko | validation | sf_data_visualization | 그래프에 쓰인 수치의 출처 표시는 영상 안에 들어가나요? | question | pending |
| BERT-A-23-1 | P2 | ko | validation | sf_screen_recording | 화면 녹화는 어떤 해상도로 진행할 예정인지 설명해 주실 수 있나요? | question | pending |
| BERT-A-25-1 | P2 | ko | validation | sf_archival_material | 자료 화면 복원 작업과 사용 허가 확인은 각각 견적에 포함되나요? | question | pending |

## unclear — 35건

| ID | 우선 | 언어 | Split | scenario_family_id | 전체 문장 | 예상 Label | 상태 |
|---|---|---|---|---|---|---|---|
| BERT-A-27-2 | P0 | en | test | sf_immersive_360 | The immersive concept is intriguing, though we have not reached an answer. | unclear | pending |
| BERT-A-33-2 | P0 | en | test | sf_food_styling | The food styling boards are helpful, but our response is still undecided. | unclear | pending |
| BERT-A-09-2 | P0 | en | train | sf_cast | The shortlist seems promising, although one colleague disagrees. We received it, but it is too early to call it either way. | unclear | pending |
| BERT-A-17-2 | P0 | en | train | sf_interview | The interview outline is useful background. We will come back with a decision. | unclear | pending |
| BERT-A-34-2 | P0 | ko | test | sf_miniature_sets | 미니어처 세트 아이디어는 이해했습니다. 좋다 나쁘다 결론을 내리지는 못했어요. | unclear | pending |
| BERT-A-08-2 | P0 | ko | train | sf_location | 장소 사진은 잘 받았습니다. 여기서 찍으면 어떨지 상상 중이에요. | unclear | pending |
| BERT-A-18-2 | P0 | ko | train | sf_script | 대본은 읽었습니다. 좋은 부분도 있는데 지금 답을 드리기는 어렵네요. | unclear | pending |
| BERT-A-24-2 | P0 | ko | validation | sf_live_captions | 실시간 자막 방식은 알겠습니다. 가능성을 열어 두고 검토할게요. | unclear | pending |
| BERT-A-29-2 | P2 | en | test | sf_stream_redundancy | The backup-stream arrangement is noted; we still need to consider our options. | unclear | pending |
| BERT-A-31-2 | P2 | en | test | sf_child_privacy | We are looking carefully at the child-privacy treatment. No decision has been made. | unclear | pending |
| BERT-A-35-2 | P2 | en | test | sf_physical_delivery | We have read the physical delivery terms. A final response will have to wait. | unclear | pending |
| BERT-A-01-2 | P2 | en | train | sf_schedule | I have seen the proposed timetable. Let me sit with it for a while. | unclear | pending |
| BERT-A-03-2 | P2 | en | train | sf_music | The soundtrack has an interesting feel. I have not decided what I think yet. | unclear | pending |
| BERT-A-05-2 | P2 | en | train | sf_aspect_ratio | The format options are on my desk. There may be something we can use. | unclear | pending |
| BERT-A-07-2 | P2 | en | train | sf_color | That grading reference is quite a look. We need to think about the mood. | unclear | pending |
| BERT-A-11-2 | P2 | en | train | sf_delivery_files | I looked through the delivery list. I am not ready to confirm it. | unclear | pending |
| BERT-A-13-2 | P2 | en | train | sf_payment_schedule | The proposed instalments are noted. Our team is still discussing them. | unclear | pending |
| BERT-A-15-2 | P2 | en | train | sf_logo_placement | The logo treatment caught our attention; we have no firm response yet. | unclear | pending |
| BERT-A-19-2 | P2 | en | train | sf_storyboard | The storyboard is with the team. We are weighing up the sequence. | unclear | pending |
| BERT-A-21-2 | P2 | en | validation | sf_data_visualization | Those chart mockups give us something to discuss; our position is still open. | unclear | pending |
| BERT-A-23-2 | P2 | en | validation | sf_screen_recording | I understand the screen-capture approach. That is an acknowledgement, not a decision yet. | unclear | pending |
| BERT-A-25-2 | P2 | en | validation | sf_archival_material | We have taken note of the archive selections. There is no conclusion from us so far. | unclear | pending |
| BERT-A-26-2 | P2 | ko | test | sf_drone | 항공 촬영 설명은 받았어요. 선택할지는 조금 더 고민하겠습니다. | unclear | pending |
| BERT-A-28-2 | P2 | ko | test | sf_sign_interpreter | 수어 통역 배치는 확인했습니다. 내부 협의가 남아 답을 보류합니다. | unclear | pending |
| BERT-A-30-2 | P2 | ko | test | sf_generated_asset_disclosure | 생성 이미지 활용 제안은 봤습니다. 판단할 시간이 좀 더 필요해요. | unclear | pending |
| BERT-A-32-2 | P2 | ko | test | sf_museum_projection | 전시 투사 시안은 잘 봤어요. 지금은 확정 의견을 드릴 수 없습니다. | unclear | pending |
| BERT-A-02-2 | P2 | ko | train | sf_runtime | 길이는 봤어요. 짧다고 해야 할지, 이 정도면 괜찮다고 해야 할지 모르겠네요. | unclear | pending |
| BERT-A-04-2 | P2 | ko | train | sf_subtitles | 자막 제안은 전달받았습니다. 담당자들과 이야기해 볼게요. | unclear | pending |
| BERT-A-06-2 | P2 | ko | train | sf_voice | 목소리 분위기는 독특하네요. 내부 의견이 아직 모이지 않았습니다. | unclear | pending |
| BERT-A-10-2 | P2 | ko | train | sf_revision_rounds | 수정 횟수 조항은 읽었습니다. 일단 내용은 알겠어요. | unclear | pending |
| BERT-A-12-2 | P2 | ko | train | sf_usage_rights | 사용권 설명은 이해했습니다만 저희 입장은 조금 더 정리해야겠네요. | unclear | pending |
| BERT-A-14-2 | P2 | ko | train | sf_animation | 애니메이션 느낌은 잘 봤습니다. 마음이 한쪽으로 정해지지는 않았어요. | unclear | pending |
| BERT-A-16-2 | P2 | ko | train | sf_product_shots | 제품 컷 설명을 보고 있습니다. 이 구성이 맞을지 아직 판단 중입니다. | unclear | pending |
| BERT-A-20-2 | P2 | ko | train | sf_audio_description | 화면 해설 제안은 검토 중입니다. 포함할지는 아직 말씀드리기 어렵습니다. | unclear | pending |
| BERT-A-22-2 | P2 | ko | validation | sf_stop_motion | 스톱모션 제안은 신선하네요. 채택 여부는 더 이야기해 봐야 합니다. | unclear | pending |

## revision_requested — 35건

| ID | 우선 | 언어 | Split | scenario_family_id | 전체 문장 | 예상 Label | 상태 |
|---|---|---|---|---|---|---|---|
| BERT-A-10-3 | P0 | en | train | sf_revision_rounds | Rewrite the editing terms to show the deadline for each feedback round. | revision_requested | pending |
| BERT-A-24-3 | P0 | en | validation | sf_live_captions | The live caption approach is useful. Change the layout to two lines and increase its contrast, then send the revision for another review. | revision_requested | pending |
| BERT-A-26-3 | P1 | en | test | sf_drone | Revise the aerial route to avoid the road and focus on the courtyard. | revision_requested | pending |
| BERT-A-28-3 | P1 | en | test | sf_sign_interpreter | Enlarge the interpreter window and keep the hands fully inside the frame. | revision_requested | pending |
| BERT-A-30-3 | P1 | en | test | sf_generated_asset_disclosure | Replace the generated city background with a clearly illustrated imaginary setting. | revision_requested | pending |
| BERT-A-32-3 | P1 | en | test | sf_museum_projection | Redesign the projection edges to keep all imagery off the doorway. | revision_requested | pending |
| BERT-A-34-3 | P1 | en | test | sf_miniature_sets | Make the miniature walls removable and update the construction drawing accordingly. | revision_requested | pending |
| BERT-A-02-3 | P1 | en | train | sf_runtime | The opening works well, but please cut the closing sequence so the film runs for ninety seconds. I will review the revised cut before deciding. | revision_requested | pending |
| BERT-A-04-3 | P1 | en | train | sf_subtitles | Change the subtitle font and move the captions clear of the product label. | revision_requested | pending |
| BERT-A-06-3 | P1 | en | train | sf_voice | Replace the energetic delivery with a calmer reading in the narration plan. | revision_requested | pending |
| BERT-A-08-3 | P1 | en | train | sf_location | Swap the outdoor courtyard for an indoor room in the location proposal. | revision_requested | pending |
| BERT-A-12-3 | P1 | en | train | sf_usage_rights | Please replace the regional usage clause with a clearly itemized territory list. | revision_requested | pending |
| BERT-A-14-3 | P1 | en | train | sf_animation | Remove the rotating icons and use simpler transitions in the animation treatment. | revision_requested | pending |
| BERT-A-16-3 | P1 | en | train | sf_product_shots | Add a shot showing the product opening and remove the spinning tabletop shot. | revision_requested | pending |
| BERT-A-18-3 | P1 | en | train | sf_script | Shorten the opening dialogue and rewrite the final call to action. | revision_requested | pending |
| BERT-A-20-3 | P1 | en | train | sf_audio_description | Move the descriptive narration into the pauses so it does not overlap dialogue. | revision_requested | pending |
| BERT-A-22-3 | P1 | en | validation | sf_stop_motion | Replace the paper figures with clay shapes in the stop-motion proposal. | revision_requested | pending |
| BERT-A-27-3 | P1 | ko | test | sf_immersive_360 | 360도 영상의 시작 시선을 입구 대신 전시물 쪽으로 바꿔 주세요. | revision_requested | pending |
| BERT-A-29-3 | P1 | ko | test | sf_stream_redundancy | 예비 송출 전환 절차를 수동 방식에서 자동 방식으로 수정해 주세요. | revision_requested | pending |
| BERT-A-31-3 | P1 | ko | test | sf_child_privacy | 얼굴뿐 아니라 이름표도 가리는 내용으로 보호 조치안을 고쳐 주세요. | revision_requested | pending |
| BERT-A-33-3 | P1 | ko | test | sf_food_styling | 음식의 윤기를 과장하는 표현을 줄이고 자연광 느낌으로 시안을 수정해 주세요. | revision_requested | pending |
| BERT-A-35-3 | P1 | ko | test | sf_physical_delivery | 납품용 저장 매체 수량을 두 개로 바꾸고 포장 목록을 수정해 주세요. | revision_requested | pending |
| BERT-A-01-3 | P1 | ko | train | sf_schedule | 촬영은 그대로 두고 초안 전달 날짜만 이틀 뒤로 옮겨 주세요. | revision_requested | pending |
| BERT-A-03-3 | P1 | ko | train | sf_music | 음악이 내레이션을 가립니다. 음량을 낮추고 도입부 곡은 교체해 주세요. | revision_requested | pending |
| BERT-A-05-3 | P1 | ko | train | sf_aspect_ratio | 정사각형 출력은 빼고 세로형 화면 구성을 새로 잡아 주세요. | revision_requested | pending |
| BERT-A-07-3 | P1 | ko | train | sf_color | 푸른 기운을 줄이고 피부색이 자연스럽게 보이도록 보정 방향을 바꿔 주세요. | revision_requested | pending |
| BERT-A-09-3 | P1 | ko | train | sf_cast | 출연 인원을 세 명에서 두 명으로 바꾸고 견적을 다시 보내 주세요. | revision_requested | pending |
| BERT-A-11-3 | P1 | ko | train | sf_delivery_files | 납품 목록에서 저해상도 미리보기는 삭제하고 무자막 마스터를 추가해 주세요. | revision_requested | pending |
| BERT-A-13-3 | P1 | ko | train | sf_payment_schedule | 지급 일정 표의 중도금 비율을 낮춘 수정안을 보내 주세요. | revision_requested | pending |
| BERT-A-15-3 | P1 | ko | train | sf_logo_placement | 마지막 로고를 중앙 대신 오른쪽 아래로 옮긴 시안을 부탁드립니다. | revision_requested | pending |
| BERT-A-17-3 | P1 | ko | train | sf_interview | 인터뷰 질문에서 개인 경력 부분을 빼고 작업 방식 질문을 늘려 주세요. | revision_requested | pending |
| BERT-A-19-3 | P1 | ko | train | sf_storyboard | 세 번째 컷과 네 번째 컷의 순서를 바꾸고 연결 장면을 추가해 주세요. | revision_requested | pending |
| BERT-A-21-3 | P1 | ko | validation | sf_data_visualization | 막대그래프를 선그래프로 바꾸고 축 단위를 더 크게 표시해 주세요. | revision_requested | pending |
| BERT-A-23-3 | P1 | ko | validation | sf_screen_recording | 화면 녹화 구간에서 마우스 움직임을 줄이고 클릭 위치를 강조해 주세요. | revision_requested | pending |
| BERT-A-25-3 | P1 | ko | validation | sf_archival_material | 자료 화면 중 흐릿한 구간은 제외하고 대체 사진으로 구성해 주세요. | revision_requested | pending |

## conditional_acceptance — 35건

| ID | 우선 | 언어 | Split | scenario_family_id | 전체 문장 | 예상 Label | 상태 |
|---|---|---|---|---|---|---|---|
| BERT-A-31-4 | P0 | en | test | sf_child_privacy | Please add a guardian-permission register. Only if those permissions are documented will we accept the filming proposal; this is not a go-ahead yet. | conditional_acceptance | pending |
| BERT-A-03-4 | P0 | en | train | sf_music | If worldwide music rights are included at this price, you have our approval. | conditional_acceptance | pending |
| BERT-A-17-4 | P0 | en | train | sf_interview | We approve the interview plan if the speaker can review the questions in advance. | conditional_acceptance | pending |
| BERT-A-21-4 | P0 | en | validation | sf_data_visualization | The visual style is approved in principle, but the sequence is accepted only once a source credit is included on every graph. | conditional_acceptance | pending |
| BERT-A-25-4 | P0 | en | validation | sf_archival_material | If written clearance for the archive clips is supplied, we accept the proposed edit. | conditional_acceptance | pending |
| BERT-A-28-4 | P0 | ko | test | sf_sign_interpreter | 수어 통역 화면을 별도 버전으로도 받을 수 있다면 제안을 승인합니다. | conditional_acceptance | pending |
| BERT-A-10-4 | P0 | ko | train | sf_revision_rounds | 편집 방향에는 동의해요. 다만 수정 가능 횟수가 세 번으로 늘어나는 조건이 충족되어야 현재 제안을 받아들이겠습니다. | conditional_acceptance | pending |
| BERT-A-20-4 | P0 | ko | train | sf_audio_description | 별도 해설 음성 파일까지 제공한다면 접근성 패키지를 수락합니다. | conditional_acceptance | pending |
| BERT-A-27-4 | P1 | en | test | sf_immersive_360 | We approve the immersive tour provided a headset compatibility check is part of delivery. | conditional_acceptance | pending |
| BERT-A-29-4 | P1 | en | test | sf_stream_redundancy | Guarantee a rehearsal of the failover and we will approve the streaming plan. | conditional_acceptance | pending |
| BERT-A-33-4 | P1 | en | test | sf_food_styling | We can accept the food styling concept if all visible ingredients are clearly identified. | conditional_acceptance | pending |
| BERT-A-35-4 | P1 | en | test | sf_physical_delivery | We will approve physical delivery if the media are encrypted before dispatch. | conditional_acceptance | pending |
| BERT-A-01-4 | P1 | en | train | sf_schedule | We can approve this schedule provided the review meeting moves to Friday. | conditional_acceptance | pending |
| BERT-A-05-4 | P1 | en | train | sf_aspect_ratio | Include a separately framed vertical cut and we will accept the package. | conditional_acceptance | pending |
| BERT-A-07-4 | P1 | en | train | sf_color | We agree to the grading proposal only if a neutral version is supplied too. | conditional_acceptance | pending |
| BERT-A-09-4 | P1 | en | train | sf_cast | The cast is acceptable if the quoted fee also covers the rehearsal. | conditional_acceptance | pending |
| BERT-A-11-4 | P1 | en | train | sf_delivery_files | We will sign off on delivery if the editable source files are added. | conditional_acceptance | pending |
| BERT-A-13-4 | P1 | en | train | sf_payment_schedule | We accept the payment schedule on condition that the last instalment follows final delivery. | conditional_acceptance | pending |
| BERT-A-15-4 | P1 | en | train | sf_logo_placement | As long as the logo remains readable on mobile, we approve the placement proposal. | conditional_acceptance | pending |
| BERT-A-19-4 | P1 | en | train | sf_storyboard | Provided the transition between the two scenes is clarified, we accept this storyboard. | conditional_acceptance | pending |
| BERT-A-23-4 | P1 | en | validation | sf_screen_recording | We can proceed with screen capture only if all account details are replaced with dummy data. | conditional_acceptance | pending |
| BERT-A-26-4 | P1 | ko | test | sf_drone | 비행 허가가 확보된다는 전제라면 항공 촬영안을 수락하겠습니다. | conditional_acceptance | pending |
| BERT-A-30-4 | P1 | ko | test | sf_generated_asset_disclosure | 생성형 이미지 사용 사실을 명시하는 조건으로 해당 연출안을 수락합니다. | conditional_acceptance | pending |
| BERT-A-32-4 | P1 | ko | test | sf_museum_projection | 개관 전 현장 정렬 테스트를 할 수 있다면 투사 영상안을 승인하겠습니다. | conditional_acceptance | pending |
| BERT-A-34-4 | P1 | ko | test | sf_miniature_sets | 세트 보관 비용이 추가되지 않는다면 미니어처 제작안을 승인하겠습니다. | conditional_acceptance | pending |
| BERT-A-02-4 | P1 | ko | train | sf_runtime | 전체 분량을 2분 이내로 줄일 수 있다면 이 안으로 진행하겠습니다. | conditional_acceptance | pending |
| BERT-A-04-4 | P1 | ko | train | sf_subtitles | 자막 방향은 좋습니다. 영어 자막 감수가 포함되는 것을 확인해 주시면 이 견적을 수락하겠습니다. 확인 전에는 착수하지 마세요. | conditional_acceptance | pending |
| BERT-A-06-4 | P1 | ko | train | sf_voice | 같은 금액으로 재녹음 1회를 보장한다면 성우 제안을 승인할 수 있습니다. | conditional_acceptance | pending |
| BERT-A-08-4 | P1 | ko | train | sf_location | 우천 시 실내 대체 장소를 확보해 주는 조건으로 촬영 장소안을 수락합니다. | conditional_acceptance | pending |
| BERT-A-12-4 | P1 | ko | train | sf_usage_rights | 사용 기간을 1년으로 연장해 주시면 계약 조건안을 승인하겠습니다. | conditional_acceptance | pending |
| BERT-A-14-4 | P1 | ko | train | sf_animation | 핵심 도형을 직접 제작한다는 조건이라면 애니메이션안을 채택하겠습니다. | conditional_acceptance | pending |
| BERT-A-16-4 | P1 | ko | train | sf_product_shots | 실제 사용 장면 한 컷을 포함할 수 있다면 제품 촬영안을 승인합니다. | conditional_acceptance | pending |
| BERT-A-18-4 | P1 | ko | train | sf_script | 전문 용어를 쉬운 말로 풀어 준다면 이 대본을 승인하겠습니다. | conditional_acceptance | pending |
| BERT-A-22-4 | P1 | ko | validation | sf_stop_motion | 모형 파손에 대비한 예비 소품이 준비된다면 스톱모션안을 승인할게요. | conditional_acceptance | pending |
| BERT-A-24-4 | P1 | ko | validation | sf_live_captions | 현장 교정 담당자가 배치되는 경우에만 실시간 자막 제안을 승인합니다. | conditional_acceptance | pending |

## explicit_acceptance — 35건

| ID | 우선 | 언어 | Split | scenario_family_id | 전체 문장 | 예상 Label | 상태 |
|---|---|---|---|---|---|---|---|
| BERT-A-04-5 | P0 | en | train | sf_subtitles | I accept the subtitle specification and its quoted cost without changes. Please tell me who will coordinate delivery; that does not affect my acceptance. | explicit_acceptance | pending |
| BERT-A-29-5 | P0 | ko | test | sf_stream_redundancy | 주 송출과 예비 송출 구성 모두 제안된 내용으로 승인합니다. | explicit_acceptance | pending |
| BERT-A-35-5 | P0 | ko | test | sf_physical_delivery | 저장 매체 납품 조건을 모두 수락합니다. 운송장 번호를 나중에 알려 주세요. 번호 안내 여부와 무관하게 현재 제안은 승인한 것입니다. | explicit_acceptance | pending |
| BERT-A-15-5 | P0 | ko | train | sf_logo_placement | 로고 위치와 크기 모두 검토를 마쳤습니다. 제안한 배치로 진행해 주세요. | explicit_acceptance | pending |
| BERT-A-26-5 | P1 | en | test | sf_drone | The aerial filming route, dates and fee are approved without further conditions. | explicit_acceptance | pending |
| BERT-A-28-5 | P1 | en | test | sf_sign_interpreter | We accept the interpreter placement and service scope shown in this version. | explicit_acceptance | pending |
| BERT-A-30-5 | P1 | en | test | sf_generated_asset_disclosure | I approve the generated-background approach and the disclosure wording in the proposal. | explicit_acceptance | pending |
| BERT-A-32-5 | P1 | en | test | sf_museum_projection | The projection design and installation scope have our approval as documented. | explicit_acceptance | pending |
| BERT-A-34-5 | P1 | en | test | sf_miniature_sets | Please proceed with the miniature build exactly as drawn; we approve the proposal. | explicit_acceptance | pending |
| BERT-A-02-5 | P1 | en | train | sf_runtime | The proposed duration is approved as written; no cuts are needed. | explicit_acceptance | pending |
| BERT-A-06-5 | P1 | en | train | sf_voice | Please book the narrator specified in the proposal; I approve the fee and scope. | explicit_acceptance | pending |
| BERT-A-08-5 | P1 | en | train | sf_location | The location and permit arrangement in this document have our unconditional approval. | explicit_acceptance | pending |
| BERT-A-10-5 | P1 | en | train | sf_revision_rounds | I agree to the two revision rounds exactly as described in the offer. My earlier request for a third round is withdrawn. | explicit_acceptance | pending |
| BERT-A-12-5 | P1 | en | train | sf_usage_rights | We accept the stated usage term and territory, with no additional requirements. | explicit_acceptance | pending |
| BERT-A-14-5 | P1 | en | train | sf_animation | The animation treatment is approved in full. Please follow this version. | explicit_acceptance | pending |
| BERT-A-16-5 | P1 | en | train | sf_product_shots | We authorize the product shot list as supplied, including its quoted budget. | explicit_acceptance | pending |
| BERT-A-18-5 | P1 | en | train | sf_script | This script version is accepted. No revisions are requested before production. | explicit_acceptance | pending |
| BERT-A-20-5 | P1 | en | train | sf_audio_description | I approve the accessibility package including the described audio track, as quoted. | explicit_acceptance | pending |
| BERT-A-22-5 | P1 | en | validation | sf_stop_motion | Go ahead with the stop-motion method and materials specified; both are approved. | explicit_acceptance | pending |
| BERT-A-24-5 | P1 | en | validation | sf_live_captions | The live captioning arrangement is accepted exactly as proposed. | explicit_acceptance | pending |
| BERT-A-27-5 | P1 | ko | test | sf_immersive_360 | 360도 투어 제작 범위에 동의하며 제안된 사양 그대로 승인합니다. | explicit_acceptance | pending |
| BERT-A-31-5 | P1 | ko | test | sf_child_privacy | 개인 식별 방지 조치가 명시된 현재 촬영안을 변경 없이 승인합니다. | explicit_acceptance | pending |
| BERT-A-33-5 | P1 | ko | test | sf_food_styling | 음식 연출안과 촬영 구성에 모두 동의합니다. 제시한 안으로 확정합니다. | explicit_acceptance | pending |
| BERT-A-01-5 | P1 | ko | train | sf_schedule | 일정표 전체를 확인했으며 제시된 날짜대로 진행하는 데 동의합니다. | explicit_acceptance | pending |
| BERT-A-03-5 | P1 | ko | train | sf_music | 음원과 사용 범위를 검토했고 추가 조건 없이 현재 제안을 승인합니다. 착수 안내는 언제 보내 주시나요? 이 질문은 승인 조건은 아닙니다. | explicit_acceptance | pending |
| BERT-A-05-5 | P1 | ko | train | sf_aspect_ratio | 가로형과 세로형 납품 규격 모두 현재 기재된 내용으로 확정해 주세요. 승인합니다. | explicit_acceptance | pending |
| BERT-A-07-5 | P1 | ko | train | sf_color | 색보정 기준과 비용에 이견 없습니다. 제안 그대로 작업을 시작해 주세요. | explicit_acceptance | pending |
| BERT-A-09-5 | P1 | ko | train | sf_cast | 출연자 구성과 촬영 조건을 모두 승인합니다. 이 명단으로 섭외를 진행해 주세요. | explicit_acceptance | pending |
| BERT-A-11-5 | P1 | ko | train | sf_delivery_files | 납품 파일 목록과 형식을 확인했습니다. 변경 없이 이대로 승인합니다. | explicit_acceptance | pending |
| BERT-A-13-5 | P1 | ko | train | sf_payment_schedule | 제시된 분할 지급 일정에 동의합니다. 조건안은 이 내용으로 승인합니다. | explicit_acceptance | pending |
| BERT-A-17-5 | P1 | ko | train | sf_interview | 인터뷰 구성과 질문 방향에 동의합니다. 제안된 구성으로 확정하겠습니다. | explicit_acceptance | pending |
| BERT-A-19-5 | P1 | ko | train | sf_storyboard | 스토리보드 전 컷을 확인했습니다. 제시된 순서와 구도를 승인합니다. | explicit_acceptance | pending |
| BERT-A-21-5 | P1 | ko | validation | sf_data_visualization | 데이터 시각화 시안과 설명 방식을 모두 승인합니다. 현재 안을 사용해 주세요. | explicit_acceptance | pending |
| BERT-A-23-5 | P1 | ko | validation | sf_screen_recording | 화면 녹화 구성은 전달된 안 그대로 수락합니다. 추가 요청은 없습니다. | explicit_acceptance | pending |
| BERT-A-25-5 | P1 | ko | validation | sf_archival_material | 자료 화면 선택과 복원 범위를 확인했으니 이 제안으로 진행하는 것을 승인합니다. | explicit_acceptance | pending |

## rejected — 35건

| ID | 우선 | 언어 | Split | scenario_family_id | 전체 문장 | 예상 Label | 상태 |
|---|---|---|---|---|---|---|---|
| BERT-A-13-6 | P0 | en | train | sf_payment_schedule | We cannot accept these payment terms and decline the offer entirely. | rejected | pending |
| BERT-A-24-6 | P0 | ko | validation | sf_live_captions | 실시간 자막 운영안에는 동의하지 않습니다. 이 제안은 종료해 주세요. | rejected | pending |
| BERT-A-27-6 | P2 | en | test | sf_immersive_360 | We are rejecting the immersive tour option. It is not the direction we will take. | rejected | pending |
| BERT-A-29-6 | P2 | en | test | sf_stream_redundancy | We decline this streaming resilience package and do not authorize it to go ahead. | rejected | pending |
| BERT-A-31-6 | P2 | en | test | sf_child_privacy | We are not accepting this child-focused filming proposal. Please stop planning it. | rejected | pending |
| BERT-A-33-6 | P2 | en | test | sf_food_styling | We have decided not to use this food styling concept and reject the proposal. | rejected | pending |
| BERT-A-35-6 | P2 | en | test | sf_physical_delivery | The physical media delivery option is declined. We will not order this package. | rejected | pending |
| BERT-A-01-6 | P2 | en | train | sf_schedule | The proposed calendar cannot work for us, so we are declining this proposal. | rejected | pending |
| BERT-A-03-6 | P2 | en | train | sf_music | The musical style is appealing, but we will not proceed with this package; please close the proposal. | rejected | pending |
| BERT-A-05-6 | P2 | en | train | sf_aspect_ratio | Neither proposed aspect-ratio package suits the campaign. We reject both. | rejected | pending |
| BERT-A-07-6 | P2 | en | train | sf_color | We are turning down the grading offer because it does not fit our visual direction. | rejected | pending |
| BERT-A-09-6 | P2 | en | train | sf_cast | We have decided against this casting proposal and will not take it forward. | rejected | pending |
| BERT-A-11-6 | P2 | en | train | sf_delivery_files | The offered file package is not sufficient, and we are rejecting it rather than requesting changes. | rejected | pending |
| BERT-A-15-6 | P2 | en | train | sf_logo_placement | We decline the logo placement concept and do not want it produced. | rejected | pending |
| BERT-A-17-6 | P2 | en | train | sf_interview | We are declining the interview format; this proposal should not proceed. | rejected | pending |
| BERT-A-19-6 | P2 | en | train | sf_storyboard | We have ruled out this storyboard and do not approve its production. | rejected | pending |
| BERT-A-21-6 | P2 | en | validation | sf_data_visualization | The proposed chart sequence will not be used. We decline this treatment. | rejected | pending |
| BERT-A-23-6 | P2 | en | validation | sf_screen_recording | We reject the screen-recording proposal and will not commission this version. | rejected | pending |
| BERT-A-25-6 | P2 | en | validation | sf_archival_material | We will pass on the archive-based edit. Please do not proceed with this offer. | rejected | pending |
| BERT-A-26-6 | P2 | ko | test | sf_drone | 드론 촬영은 진행하지 않기로 했으므로 해당 제안을 거절합니다. | rejected | pending |
| BERT-A-28-6 | P2 | ko | test | sf_sign_interpreter | 수어 통역 서비스의 취지는 좋지만 이번 건에서는 해당 제안을 채택하지 않겠습니다. 추가 수정안을 요청하는 것은 아닙니다. | rejected | pending |
| BERT-A-30-6 | P2 | ko | test | sf_generated_asset_disclosure | 생성 이미지 활용안은 승인하지 않기로 결정했습니다. 이 방향은 진행하지 마세요. | rejected | pending |
| BERT-A-32-6 | P2 | ko | test | sf_museum_projection | 전시 투사 영상 제안을 받아들이지 않겠습니다. 설치 준비는 하지 마세요. | rejected | pending |
| BERT-A-34-6 | P2 | ko | test | sf_miniature_sets | 미니어처 세트 제작안은 거절합니다. 자재 주문을 진행하지 마세요. | rejected | pending |
| BERT-A-02-6 | P2 | ko | train | sf_runtime | 제시된 분량으로는 목적을 달성할 수 없어 이번 안을 거절합니다. | rejected | pending |
| BERT-A-04-6 | P2 | ko | train | sf_subtitles | 자막 구성은 저희 요구와 달라 채택하지 않겠습니다. | rejected | pending |
| BERT-A-06-6 | P2 | ko | train | sf_voice | 이번 성우 섭외안은 수락하지 않겠습니다. 진행을 멈춰 주세요. | rejected | pending |
| BERT-A-08-6 | P2 | ko | train | sf_location | 제안된 장소에서는 촬영하지 않겠습니다. 해당 장소안은 거절합니다. | rejected | pending |
| BERT-A-10-6 | P2 | ko | train | sf_revision_rounds | 수정 정책을 수용할 수 없으므로 이 편집 제안은 진행하지 않겠습니다. | rejected | pending |
| BERT-A-12-6 | P2 | ko | train | sf_usage_rights | 해당 사용권 제한에는 동의할 수 없습니다. 이번 제안을 거절하겠습니다. | rejected | pending |
| BERT-A-14-6 | P2 | ko | train | sf_animation | 이 애니메이션 연출 방향은 채택하지 않기로 했습니다. | rejected | pending |
| BERT-A-16-6 | P2 | ko | train | sf_product_shots | 제품 촬영 제안은 이번에 채택하지 않겠습니다. 제작하지 말아 주세요. | rejected | pending |
| BERT-A-18-6 | P2 | ko | train | sf_script | 현재 대본안은 거절합니다. 해당 내용으로 촬영을 시작하지 마세요. | rejected | pending |
| BERT-A-20-6 | P2 | ko | train | sf_audio_description | 이번 화면 해설 패키지는 이용하지 않기로 결정했습니다. 제안을 거절합니다. | rejected | pending |
| BERT-A-22-6 | P2 | ko | validation | sf_stop_motion | 스톱모션 방식은 이번 영상에 사용하지 않겠습니다. 제안은 불수락입니다. | rejected | pending |

