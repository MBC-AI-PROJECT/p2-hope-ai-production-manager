"""STEP02-B 전용 합성 fixture. 공식 업무 실행·운영 승인이 아니다."""
import copy
import json
from pathlib import Path
from context_fixtures import make_context, reseal
from negotiator.canonical_hash import canonical_hash, body_hash

ROOT = Path(__file__).resolve().parents[1]


def make_case(body):
    request, bundle, run = make_context()
    project = bundle['backend_records'][0]['payload']['data']
    project['requirements'].update(budget_krw=5000000, location_label='서울', delivery_date='2026-12-20')
    # Scenario A의 기존 제안 금액. Backend 계산 결과를 흉내 낸 고정 합성값이다.
    for estimate in (bundle['backend_records'][1]['payload']['data']['items'][0],
                     bundle['backend_records'][2]['payload']['data']):
        estimate.update(subtotal_krw=5000000,taxable_krw=5000000,total_krw=5000000)
    bundle['backend_records'][2]['payload']['data']['scope'] = {
        'shoot_days': 2, 'crew': 3, 'equipment': '기본 장비', 'camera_count': 1,
        'deliverables': '홍보영상 1편', 'revision_rounds': 1,
        'production_scope': '홍보영상 제작', 'discount_basis_points': 0,
    }
    request['response']['body'] = body
    request['response']['body_hash'] = body_hash(body)
    bundle['backend_records'][3]['payload']['data']['items'][0]['body'] = body
    for record in bundle['supporting_records']:
        if record['kind'] == 'reply_evidence':
            record['data']['body_hash'] = body_hash(body)
        elif record['kind'] == 'response_order':
            record['data']['events'][0]['body_hash'] = body_hash(body)
    inventory = json.loads((ROOT/'evidence/reference_inventory.json').read_text(encoding='utf-8'))
    entries = []
    for i, row in enumerate(inventory['references']):
        if not row['path'].endswith('.json'):
            continue
        entries.append(dict(reference_id=f'SYNTH-REF-{i}', title='합성 시험에서 고정한 Reference',
            version='test',source_kind='user_supplied',source_uri=f'https://example.invalid/reference/{i}',
            authority_status='candidate',approval_reference_id=None,raw_sha256=row['sha256'],canonical_hash=None,
            byte_length=row['bytes'],retrieved_at='2026-12-04T00:00:00Z',
            local_relative_path=Path(row['path']).name,status='NOT_VERIFIED',required_for=['engine-test']))
    manifest=dict(manifest_id='SYNTH-ENGINE-M',schema_version='negotiator.manifest.v0.2',entries=entries)
    anchor=dict(anchor_id='SYNTH-ENGINE-A',approval_reference_id='SYNTH-TEST-ONLY',
        approved_manifest_hash=canonical_hash('manifest',manifest),pinned_sources=[
            {k:e[k] for k in ('reference_id','source_uri','raw_sha256')} for e in entries],
        canonicalization_version='jcs-rfc8785.v1')
    ref=dict(manifest_id=manifest['manifest_id'],manifest_hash=anchor['approved_manifest_hash'],trust_anchor_id=anchor['anchor_id'])
    request['reference_manifest']=copy.deepcopy(ref)
    bundle['manifest_ref']=copy.deepcopy(ref)
    reseal(request,bundle)
    return request,bundle,run,manifest,anchor
