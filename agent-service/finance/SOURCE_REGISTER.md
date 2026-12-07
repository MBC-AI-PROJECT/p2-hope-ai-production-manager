# Finance 출처 및 무결성 기록

2026-12-07 / 승인 설계 V0.2 / API candidate 고정 기준

## 설계

Workspace `11_FINANCE_AGENT_DOCUMENTS/STEP01_BASELINE_V0.2`의 문서·검증 파일 6개를 읽고 이동 전 승인 기록과 크기·SHA-256을 대조했다. 최종 재확인 6/6 일치. 파일별 값은 [design-manifest.json](references/design-manifest.json)에 있다. 원본은 수정하지 않았다.

- [Architecture & Functional Specification V0.2](https://drive.google.com/file/d/1GPwcLGm82D0sG6_4Pl1XoXQnCUrTaZIS/view)
- [Input / Output Schema V0.2](https://drive.google.com/file/d/1YbG59xJINigZdhDVs5M1wpphvZF_naz8/view)
- [QA & Offline Demo V0.2](https://drive.google.com/file/d/16looDdj9PC40H3qOO_LAGjunKbbS6_eD/view)
- [README V0.2](https://drive.google.com/file/d/1UlmXAVY3pvurcbikRxjTGMMO3Vv9Dd_s/view)
- [Correction Report](https://drive.google.com/file/d/1E6XG2r8p8I9SKkB3pzIA16Hphh1M7RTL/view)

보존 Receipt JSON은 당시 Drive readback 증거다. 현재 설계 승인은 사용자의 FAST TRACK 지침이며 과거 문서의 당시 미승인 상태를 소급 변경하지 않았다. Schema 추출 시 두 JSON 객체의 완전 동일성을 확인했으며 추출물 Canonical Hash도 기록했다.

## 공식 Reference 5개

[manifest.json](references/manifest.json)에 각 파일의 정확한 파일명·Drive URL·부모·MIME·크기·SHA-256을 기록했다. 공식 부모는 `1AK3MpPwfRCxVeTDyYA8SXRj6PEN_HTHz`다. 원본 CRLF 바이트를 보존했다. Drive metadata와 실제 다운로드 바이트 5/5 일치, [기존 Reference Register V0.2](https://drive.google.com/file/d/1l0rs8dft5tgSUKk4IgVzF0ABbYvXKU9z/view)의 원본 Hash 5/5 일치다.

| Reference | Bytes | 증거 수준 |
|---|---:|---|
| OpenAPI V0.14-candidate | 332786 | 정적 계약, 46 Operations / 150 Schemas |
| OpenAPI V0.13-candidate | 298705 | 호환 비교, 기존 Operation·Schema 변경 0 |
| Fulfillment EXPECTED | 7295 | 기대 응답 예제, 실제 API 결과 아님 |
| Invoice EXPECTED | 6066 | 기대 응답 예제 및 오류 계약 |
| Agent Run EXPECTED | 7986 | 향후 통합 참고, Finance 직접 호출 없음 |

`fixtures/`는 별도 파생 합성 자료다. Invoice 금액/문서 tuple은 EXPECTED 예시를 인용하되 project·contract·payment·human approval·delivery·validation·unresolved 등 연결은 synthetic.py에서 명시적으로 만든 격리 테스트 데이터다. 공식 예제의 서로 다른 행을 실제 사건 기록으로 주장하지 않는다. fixture 원본과 manifest는 Runtime이 변경하지 않는다.

## Python 패키지

- 공식 [NuGet python 3.12.10](https://www.nuget.org/packages/python/3.12.10), 다운로드 `https://api.nuget.org/v3-flatcontainer/python/3.12.10/python.3.12.10.nupkg`.
- 14515433 bytes, SHA-256 `0eb85c2dfccccf1b17352de4c397f69194035b7d37149eacc16f1147d93de3b8`.
- 기존 Visual Studio BuildTools NuGet 7.11.0.24 라이브러리의 공식 PackageSignatureVerifier, IntegrityVerificationProvider, SignatureTrustAndValidityVerificationProvider와 VerifyCommandDefaultPolicy를 사용했다. isValid=true, 두 Trust 결과 Valid, issue code 모두 0. 신규 검증 도구 설치 없음.
- NuGet.org Repository 서명, owners CPython/steve.dower. Repository 인증서 SHA-256 `1F4B311D9ACC115C8DC8018B5A49E00FCE6DA8E2855F9F014CA6F34570BC482D`.
- 로그: Workspace `_TOOLS/INSTALLERS/python312-nuget-verification.json`. 기존 EXE/asc/GPG 검증 파일은 보존했고 이번 설치에는 사용하지 않았다.
- 압축 해제 전 traversal·중복 경로·symlink·외부경로·크기 제한 검사: 1329 entries, 39200793 uncompressed bytes. 기존 설치 덮어쓰기 없음.

Wheel 7개는 공식 PyPI 배포 파일 크기·SHA-256과 대조했다. `_TOOLS/WHEELHOUSE/FINANCE_PY312/wheel-verification.json`에 공식 URL·버전·requires_dist가 있고 `finance-py312-verified.lock`은 모든 직접·전이 의존성을 해시 고정한다. 설치는 Finance venv에 isolated/no-cache/no-index/only-binary/require-hashes 방식으로 수행했다.

전이 버전: attrs 26.1.0, jsonschema-specifications 2025.9.1, referencing 0.37.0, rpds-py 2026.9.1, typing_extensions 4.16.0. 버전은 이번 실제 resolver 선택이며 다른 Agent의 설치 상태를 변경하지 않았다.
