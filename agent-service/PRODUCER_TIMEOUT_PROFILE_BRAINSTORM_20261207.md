# BRAINSTORM — Producer V0.4.1 Timeout Profile
2026-12-07 · TEAM HOPE

V0.4 기본30초를 유지하고 명시 Profile request-60-v041에서만 Request60/Case120/Batch240초를 적용하도록 제품2파일을 최소 수정했습니다.
OpenAI gpt-6.1-terra / L03-01 단일 / MOCK ONLY만 허용하며 모델5·도구20·토큰200000/8192·사례USD1.30·전체USD3·retry0은 그대로입니다.
CLI와 직접 Adapter 양쪽에서 Profile 적용범위를 검사합니다. Profile이 승인scope에 포함되고 사례limits_hash도 달라져 기존승인으로 실행할 수 없습니다.
최종 실제검증은 신규20 PASS + 기존영향회귀57 PASS입니다. 기존251개전체 반복이나 실제60초대기·유료호출은 하지 않았습니다. 합성Clock/Stub과test_only임시원장으로deadline최소값·timeout후중단·불확실예약보존·Mock/Schema/Mapper를 확인했습니다.
신규 scope: 033d2c9fb226c7661f31317a561958f5b50e15f65bac8aed58f934f3738b3d2f.
엔진명은 runtime0.4이며 V0.4.1은이번Profile패치명입니다. prepare는approved=false/PREPARED_NOT_EXECUTED입니다.
기존 request_end 중복로그는 원본보존을 위해 수정하지 않았고 원인(model_turn 및 run 이중emit)을 정리했습니다. 요청수는provider_requests/유일model_request_index로 집계해야 합니다.
두번째LIVE의 정확한지연원인은NOT_DETERMINED이며60초가계획성공·비용개선을보장하지않습니다. 실제Provider60초수락·품질은NOT_TESTED입니다.
코드는기준1910eab위uncommitted변경입니다. Commit/Push/PR/Merge 없음. 기존437개snapshot동일,제품2개만변경했습니다.
세번째LIVE는별도사람승인·새UUID/15분만료/새guard및새운영자실행절차검토가필요합니다. 기존STEP17스크립트는옛scope·2사례·30초이므로재사용하지않습니다. 실제승인/guard/원장/키에는접근하지않았습니다.
공식보고서·증거·일지·인계요약을Drive저장및해시검증후STEP05를중단합니다.
