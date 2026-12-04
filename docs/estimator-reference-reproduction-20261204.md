# 개인정보 원본 공급 및 오프라인 재현

공식 원문 두 개는 개인정보가 있어 Git 제외한다. `agent-service/.gitignore`가 기존 로컬 사본을 보호하고 `local-estimator-private/.gitignore`는 원본 다운로드와 격리 검증 폴더 전체를 제외한다. 무결성 검증은 계속 필수이며 기존 테스트 및 references/manifest.json은 수정하지 않았다.

## 권한 있는 팀원의 확보 절차

1. 본인의 공식 Drive 접근 권한으로 아래 링크를 연다. 두 파일은 Google Docs가 아닌 **text/markdown 업로드 파일**이다. 다운로드로 원래 바이트를 확보한다. Google Docs 열기/변환/Markdown 재내보내기는 사용하지 않는다.
2. 저장소 루트의 `local-estimator-private/raw/`를 만들고 다운로드 파일을 아래 로컬 이름으로 저장한다. 내용을 편집하거나 인코딩/줄바꿈을 변경하지 않는다.
3. 아래 공급 명령을 실행한다. 도구는 네트워크나 계정 인증을 수행하지 않는다. 실제 계정/API Key 설정은 필요 없다.

| 공식 파일 | Drive 원문 | 로컬 raw 파일명 | raw SHA-256 |
|---|---|---|---|
| P2_MASTER_PLAN_20261201_v0.3.md | https://drive.google.com/file/d/133msaCq6sn0nCfEWRg5E9ZLeXq5s1Bup/view | master-plan.md | a2db527e1ce8062d92459378e3ca193f1f129c4414e0b1c98c2fb7a1696417ef |
| P2_AI_AGENT_AUTOMATION_PLAN_김형석_20261201_v0.1.md | https://drive.google.com/file/d/12GpPJpiP6QEeyMLp1EBSkT0KYqqpG2Sw/view | automation-plan.md | ff14631b2bd6906b5fba2f19d9ffe4ade1210d26a29448799335d663ee676f68 |

2026-12-04 인증된 Drive 원본 다운로드의 실제 바이트(111789/39692 bytes)와 Drive SHA-256 메타데이터가 일치했다. 기존 manifest의 두 항목은 **connector_text_utf8 사본**의 해시이며 raw 다운로드 해시가 아니다. 공급 도구는 raw 해시 검사 후 UTF-8 strict decode → CRLF를 LF로 변경 → LF 정확히 1개 추가 → BOM 없는 UTF-8로 기록한다. 이 절차로 기존 사본 해시가 재현됨을 확인했다. trim 또는 임의 정규화를 추가하지 않는다.

출력은 기존 위치 `agent-service/estimator/references/master-plan.md`, `automation-plan.md`이며 기대 해시는 각각 `9f2b1f6ecc7136d46dfee07fd3b5e253c292aa7541bbb0f60cfa5bbf90329552`, `e86c4f85d687af26ae5cecde473c7a9a7ab5461966feb84415206d73e3dfd9d9`이다. 개인정보 제거 사본이 아닌 **검증 가능한 비공개 파생 사본**이다. raw와 파생본 모두 Git 제외한다. 기존 원본·manifest는 보존한다.

```powershell
python agent-service/verify_estimator.py --scope product
python agent-service/supply_estimator_references.py --raw-dir local-estimator-private/raw
python agent-service/verify_estimator.py --scope references
python agent-service/verify_estimator.py --scope full
```

Python 3.12와 `agent-service/requirements-estimator.txt`의 의존성을 사용한다. CLI는 agent-service에서 `python -m estimator.demo --output <새 결과 파일>`로 별도 실행할 수 있다.

product는 원본 감사 테스트 1개만 별도 범위로 분리하며 reference_integrity=NOT_TESTED라고 기록한다. references는 기존 원본 무결성 테스트를 그대로 실행한다. full은 기본값이며 모든 테스트와 데모를 실행한다. 누락 또는 변조 시 full/references는 nonzero exit와 FAIL이다. 실제 Backend/DB/LLM은 사용하지 않는다.

## 오류 안내

- RAW_MISSING: 권한 있는 사용자로 원래 업로드 파일을 다운로드해 지정 이름으로 저장한다.
- RAW_HASH_MISMATCH: 내보내기/편집/다른 버전인지 확인한다. 기대 해시를 바꿔 통과시키지 않는다.
- DERIVED_HASH_MISMATCH: 변환·출처 검토가 필요하다. 원본 manifest를 변경하지 않는다.
- EXISTING_FILE_CONFLICT: 기존 파일을 덮어쓰지 않고 중단한다. 해당 원본을 보존하고 담당자에게 검토 요청한다.
- 원본 무결성 테스트 FileNotFoundError/해시 assertion 실패: 전체 검증 FAIL이며 제품 PASS로 대체할 수 없다.

공식 Drive 버전이 바뀌면 현재 고정 해시로 차단된다. 승인된 출처 버전 관리가 필요하며 자동 최신화하지 않는다. 접근 권한 자체와 다른 팀원의 PC 재현은 별도 확인 대상이다.
