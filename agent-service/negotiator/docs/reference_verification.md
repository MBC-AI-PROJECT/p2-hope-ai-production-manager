# Reference 무결성 검증 — 2026-12-04

## 최종 원문 대조 결과

`../evidence/reference_inventory.json`은 실제 파일 크기·SHA와 감사 기준을 보관하는
provenance inventory다. 승인된 운영 Manifest/TrustAnchor가 아니다.
공식 JSON 4개는 모두 감사 기준과 원본 바이트 SHA-256이 일치한다.
MASTER V0.4는 과거 로컬 snapshot 기준과 일치하며 Drive 원본 바이트 검증은 아니다.

MASTER V0.3 감사 원문 문자열은 65자리다.
`9f2b1f6ecc7136d46dffee07fd3b5e253c292aa7541bbb0f60cfa5bbf90329552`
실제 로컬 snapshot SHA-256은 64자리다.
`9f2b1f6ecc7136d46dfee07fd3b5e253c292aa7541bbb0f60cfa5bbf90329552`
원문을 수정하거나 일치로 처리하지 않았다. 판정은 REVIEW_REQUIRED이며 CT의 기준 확인이 필요하다.
이 자료를 검증된 운영 pin으로 등록하지 않았다. JSON 4개 일치 판정과 구분한다.

설계 V0.2·V0.1·감사·최초 지시서 추출본은 인계 receipt Hash만 기록한다.
인계 이전 독립 기준 Hash가 없으므로 과거 원본과 byte-identical이라고 주장하지 않는다.
특히 최초 지시서 추출본은 원본 바이트 동일성 NOT_TESTED다.
인계 자료는 수정·staging하지 않았고 별도 검토 전 Commit 대상에서 제외한다.

## 검증 모듈

설계 V0.2 9절의 `ReferenceManifest`와 `TrustAnchor`를 별도 검증한다. `verify_references(manifest, *, trusted_anchor, source_root)`는 schema, manifest canonical hash, 외부 pin의 source URI·raw hash, 로컬 경로·바이트 수·raw hash를 확인한다. source_root 밖 경로, 절대 경로, Windows drive·ADS·역슬래시 우회, 누락, 변조, 중복 ID/pin을 차단한다. resolve된 symlink/junction 대상도 root 내부여야 한다. 파일 최대 10 MiB이며 bounded read를 사용한다.

신뢰 경계: trusted_anchor는 사용자 입력·Context Bundle에서 추출하면 안 된다. 별도 승인된 launcher 설정으로만 공급해야 한다. Python 저수준 함수는 호출자가 전달한 객체의 실제 승인 사실을 인증할 수 없다. API의 keyword 인수는 이러한 책임을 명시하며, 현재 승인된 운영 anchor는 없다. None은 NEG_TRUST_ANCHOR_MISSING으로 차단된다. 승인 ID·과거 Manifest Hash를 새로 만들어 운영 승인을 주장하지 않았다.

성공 결과 VERIFIED는 바이트 무결성 결과다. entry의 authority_status는 그대로 유지하므로 candidate/EXPECTED 자료를 approved로 승격하지 않는다. 입력 Manifest도 수정하지 않는다. 각 entry와 외부 pinned_sources의 reference ID 집합은 정확히 같아야 한다. 선택적 entry canonical_hash가 있으면 record 용도의 내부 JCS 해시와 대조한다. 텍스트 원본은 raw hash로 검증하고 canonical_hash는 null로 둔다.

현재 references의 Backend 4개는 SOURCE_HANDOVER에서 복사한 원본이며 감사 기준 raw SHA-256 대조와 운영 TrustAnchor 승인 절차는 서로 다르다. MASTER PLAN 로컬 snapshot은 Drive 원본 바이트로 표시하지 않는다. 운영 Manifest는 NOT_VERIFIED 상태를 보존해야 한다. 승인 anchor가 없으므로 운영 신뢰 검증 전체는 BLOCKED/REVIEW_REQUIRED이고 원본 해시 일치만으로 이를 해제하지 않는다.

테스트의 anchor/approval ID는 명시적으로 synthetic이며 example.invalid URI와 임시 생성 JSON만 사용한다. 실제 승인 기록이 아니다. 최초 RED는 모듈 미구현 ImportError 1건, 구현 후 9 tests PASS: 합성 성공 및 candidate 보존, anchor 누락, raw 변조, Manifest·원본 동시 변조, 파일 누락, 경로 이탈 5개 변형, 외부 pin 불일치, 중복 reference, source URI 불일치. `test_references.py`를 기존 가상환경 Python `-B -m unittest discover`로 실행했다.

한계: 승인된 운영 anchor 배치와 human review는 미완료. 실행 중 파일 시스템 자체를 변경할 권한을 가진 공격자에 대한 OS 수준 격리나 승인 데이터 전자서명은 구현 범위 밖이다. 외부 통신은 수행하지 않는다.
