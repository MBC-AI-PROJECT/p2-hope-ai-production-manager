"""Backend wire-contract checks using HTTP MockTransport; no server or credentials."""
from copy import deepcopy
import json
import unittest

import httpx2

from communication_agent import load_package
from backend_adapter import BackendAdapter, BackendError


def inputs():
    return deepcopy(load_package()['scenarios']['normal_inquiry']['backend'])


def envelope(data):
    return {'data': data, 'meta': {'request_id': 'req_offline', 'schema_version': '1.1'}}


def receipt():
    return envelope({'document_version_id': 'DOC-001', 'target_type': 'EMAIL', 'target_id': 'DRAFT-001',
                     'target_version': 1, 'content_hash': 'a' * 64, 'status': 'draft'})


def draft():
    return {'project_id': 'PRJ-001', 'recipients': ['client-001@example.invalid'],
            'subject': 'Synthetic draft', 'body': 'Review only.', 'related_estimate_document_id': None}


def saved_draft():
    result = receipt()['data']
    result.update(draft(), materialization_status='ready', created_at='2026-12-03T00:00:00Z',
                  approval_status=None, approval_history=[])
    return envelope(result)


class BackendAdapterTests(unittest.IsolatedAsyncioTestCase):
    def make(self, handler, **kwargs):
        adapter = BackendAdapter(base_url='https://backend.invalid/api/v1', read_token='offline-read',
                                 write_token='offline-write', project_ids={'PRJ-001'},
                                 transport=httpx2.MockTransport(handler), **kwargs)
        self.addAsyncCleanup(adapter.close)
        return adapter

    async def test_project_read_uses_real_route_and_read_credential(self):
        seen = []
        def handler(request):
            seen.append(request)
            return httpx2.Response(200, json=inputs()['project_response'])
        adapter = self.make(handler)
        result = await adapter.get_project('PRJ-001')
        self.assertEqual(result['data']['project_id'], 'PRJ-001')
        self.assertEqual(str(seen[0].url), 'https://backend.invalid/api/v1/projects/PRJ-001')
        self.assertEqual(seen[0].headers['authorization'], 'Bearer offline-read')
        self.assertNotIn('idempotency-key', seen[0].headers)
        self.assertEqual(adapter.transport_kind, 'mock_http')

    async def test_email_pages_are_merged_only_after_complete_traversal(self):
        seen = []
        first = inputs()['emails_response']
        first['data']['next_cursor'] = 'opaque-cursor'
        second = deepcopy(first)
        second['data']['items'][0]['email_id'] = 'EML-002'
        second['data']['next_cursor'] = None
        def handler(request):
            seen.append(request)
            return httpx2.Response(200, json=first if len(seen) == 1 else second)
        result = await self.make(handler).get_project_emails('PRJ-001')
        self.assertEqual([e['email_id'] for e in result['data']['items']], ['EML-001', 'EML-002'])
        self.assertIsNone(result['data']['next_cursor'])
        self.assertEqual(seen[1].url.params['cursor'], 'opaque-cursor')
        self.assertEqual(seen[0].url.params['limit'], '100')

    async def test_email_cursor_cycle_fails_without_returning_partial_context(self):
        body = inputs()['emails_response']
        body['data']['next_cursor'] = 'same'
        count = 0
        def handler(request):
            nonlocal count
            count += 1
            data = deepcopy(body)
            data['data']['items'][0]['email_id'] = 'EML-' + str(count)
            return httpx2.Response(200, json=data)
        with self.assertRaises(BackendError) as failure:
            await self.make(handler).get_project_emails('PRJ-001')
        self.assertEqual(failure.exception.code, 'CONTEXT_INCOMPLETE')
        self.assertEqual(count, 2)

    async def test_partial_email_failure_and_limits_are_not_success(self):
        for mode in ('second_error', 'page_limit', 'email_limit'):
            count = 0
            def handler(request):
                nonlocal count
                count += 1
                if mode == 'second_error' and count == 2:
                    return httpx2.Response(503, json={'error': {'code': 'SERVICE_UNAVAILABLE', 'message': 'private', 'details': {}}, 'request_id': 'req_offline'})
                body = inputs()['emails_response']
                body['data']['next_cursor'] = 'next'
                if mode == 'email_limit':
                    second = deepcopy(body['data']['items'][0]); second['email_id'] = 'EML-002'
                    body['data']['items'].append(second)
                return httpx2.Response(200, json=body)
            with self.subTest(mode=mode), self.assertRaises(BackendError):
                await self.make(handler, max_pages=1 if mode == 'page_limit' else 10,
                                max_emails=1 if mode == 'email_limit' else 200).get_project_emails('PRJ-001')

    async def test_cross_project_duplicate_and_non_synthetic_emails_are_rejected(self):
        for kind in ('project', 'duplicate', 'synthetic'):
            body = inputs()['emails_response']
            if kind == 'project': body['data']['items'][0]['project_id'] = 'PRJ-OTHER'
            if kind == 'duplicate': body['data']['items'].append(deepcopy(body['data']['items'][0]))
            if kind == 'synthetic': body['data']['items'][0]['synthetic'] = False
            with self.subTest(kind=kind), self.assertRaises(BackendError):
                await self.make(lambda request: httpx2.Response(200, json=body)).get_project_emails('PRJ-001')

    async def test_scope_and_path_traversal_are_blocked_before_http(self):
        seen = []
        adapter = self.make(lambda request: seen.append(request))
        for project in ('PRJ-OTHER', '../projects', 'PRJ-001?leak=1', '', True):
            with self.subTest(project=project), self.assertRaises(BackendError):
                await adapter.get_project(project)
        self.assertEqual(seen, [])

    async def test_unexpected_project_schema_and_identity_are_rejected(self):
        for kind in ('missing', 'identity', 'meta', 'boolean_revision'):
            body = inputs()['project_response']
            if kind == 'missing': del body['data']['requirements']
            if kind == 'identity': body['data']['project_id'] = 'PRJ-OTHER'
            if kind == 'meta': body['meta']['schema_version'] = '9.9'
            if kind == 'boolean_revision': body['data']['revision'] = True
            with self.subTest(kind=kind), self.assertRaises(BackendError):
                await self.make(lambda request: httpx2.Response(200, json=body)).get_project('PRJ-001')

    async def test_b07_sends_non_null_changes_revision_and_original_key(self):
        seen = []
        body = inputs()['project_response']; body['data'].pop('contract'); body['data'].pop('contract_id')
        body['data']['revision'] = 2
        body['data']['requirements']['location_label'] = 'SYNTH-SET-002'
        def handler(request):
            seen.append(request)
            return httpx2.Response(200, json=body)
        result = await self.make(handler, allow_writes=True).update_requirements(
            'PRJ-001', expected_revision=1, requirements={'location_label': 'SYNTH-SET-002'},
            source_email_id='EML-001', idempotency_key='operation:requirements')
        request = seen[0]
        self.assertEqual(request.method, 'PATCH')
        self.assertEqual(request.url.path, '/api/v1/projects/PRJ-001/requirements')
        self.assertEqual(request.headers['authorization'], 'Bearer offline-write')
        self.assertEqual(request.headers['idempotency-key'], 'operation:requirements')
        self.assertEqual(json.loads(request.content), {'expected_revision': 1,
                         'requirements': {'location_label': 'SYNTH-SET-002'}, 'source_email_id': 'EML-001'})
        self.assertEqual(result['data']['revision'], 2)

    async def test_b07_unknown_null_extra_empty_and_invalid_values_never_reach_http(self):
        seen = []
        adapter = self.make(lambda request: seen.append(request), allow_writes=True)
        for changes in ({}, {'shoot_date': None}, {'missing_fields': []}, {'shoot_days': 2},
                        {'budget_krw': True}, {'budget_krw': -1}, {'shoot_date': '2026-02-30'}, {'video_type': ''}):
            with self.subTest(changes=changes), self.assertRaises(BackendError):
                await adapter.update_requirements('PRJ-001', expected_revision=1, requirements=changes,
                                                 source_email_id='EML-001', idempotency_key='test-key')
        self.assertEqual(seen, [])

    async def test_b07_invalid_revision_source_and_key_are_rejected(self):
        adapter = self.make(lambda request: self.fail('HTTP must not be called'), allow_writes=True)
        for revision, source, key in ((True, 'EML-001', 'key'), (0, 'EML-001', 'key'),
                                     (1, '../bad', 'key'), (1, 'EML-001', 'bad key'), (1, 'EML-001', 'a' * 129)):
            with self.subTest(revision=revision, source=source, key=key), self.assertRaises(BackendError):
                await adapter.update_requirements('PRJ-001', expected_revision=revision, requirements={'budget_krw': 0},
                                                 source_email_id=source, idempotency_key=key)

    async def test_write_default_is_disabled(self):
        adapter = self.make(lambda request: self.fail('HTTP must not be called'))
        with self.assertRaises(BackendError) as failure:
            await adapter.create_draft(draft(), idempotency_key='draft-key')
        self.assertEqual(failure.exception.code, 'WRITE_NOT_APPROVED')

    async def test_b08_payload_receipt_and_b09_document_version_id(self):
        seen = []
        def handler(request):
            seen.append(request)
            return httpx2.Response(201, json=receipt()) if request.method == 'POST' else httpx2.Response(200, json=saved_draft())
        adapter = self.make(handler, allow_writes=True)
        stored = await adapter.create_draft(draft(), idempotency_key='draft-key')
        fetched = await adapter.get_draft(stored['data']['document_version_id'], project_id='PRJ-001')
        self.assertEqual(seen[0].url.path, '/api/v1/email-drafts')
        self.assertNotIn('expected_revision', json.loads(seen[0].content))
        self.assertEqual(seen[1].url.path, '/api/v1/email-drafts/DOC-001')
        self.assertEqual(seen[1].headers['authorization'], 'Bearer offline-read')
        self.assertIsNone(fetched['data']['approval_status'])
        self.assertEqual(fetched['data']['approval_history'], [])

    async def test_b08_non_synthetic_recipient_extra_fields_and_empty_text_blocked(self):
        adapter = self.make(lambda request: self.fail('HTTP must not be called'), allow_writes=True)
        for field, value in (('recipients', ['real@example.com']), ('expected_revision', 1),
                             ('subject', ' '), ('body', ''), ('recipients', [])):
            body = draft(); body[field] = value
            with self.subTest(field=field, value=value), self.assertRaises(BackendError):
                await adapter.create_draft(body, idempotency_key='draft-key')

    async def test_b09_cross_project_wrong_document_and_bad_approval_reference_blocked(self):
        for field, value in (('project_id', 'PRJ-OTHER'), ('document_version_id', 'DOC-OTHER'),
                             ('target_type', 'ESTIMATE'), ('content_hash', 'bad')):
            body = saved_draft(); body['data'][field] = value
            with self.subTest(field=field), self.assertRaises(BackendError):
                await self.make(lambda request: httpx2.Response(200, json=body)).get_draft('DOC-001', project_id='PRJ-001')

    async def test_same_key_same_body_is_preserved_and_different_body_is_blocked(self):
        seen = []
        def handler(request):
            seen.append(request)
            return httpx2.Response(201, json=receipt())
        adapter = self.make(handler, allow_writes=True)
        await adapter.create_draft(draft(), idempotency_key='draft-key')
        await adapter.create_draft(draft(), idempotency_key='draft-key')
        changed = draft(); changed['body'] = 'Different text'
        with self.assertRaises(BackendError) as failure:
            await adapter.create_draft(changed, idempotency_key='draft-key')
        self.assertEqual(failure.exception.code, 'IDEMPOTENCY_CONFLICT')
        self.assertEqual(len(seen), 2)
        self.assertEqual(seen[0].content, seen[1].content)

    async def test_http_business_errors_are_safe_and_not_automatically_retried(self):
        for status, code in ((401, 'UNAUTHENTICATED'), (403, 'FORBIDDEN'), (404, 'NOT_FOUND'),
                             (409, 'STALE_VERSION'), (409, 'IDEMPOTENCY_CONFLICT'), (422, 'INVALID_INPUT'),
                             (500, 'INTERNAL_ERROR'), (503, 'SERVICE_UNAVAILABLE')):
            seen = []
            def handler(request):
                seen.append(request)
                return httpx2.Response(status, json={'error': {'code': code, 'message': 'private-secret',
                                       'details': {'token': 'private-secret'}}, 'request_id': 'req_safe'})
            adapter = self.make(handler)
            with self.subTest(code=code), self.assertRaises(BackendError) as failure:
                await adapter.get_project('PRJ-001')
            self.assertEqual(failure.exception.code, code)
            self.assertEqual(failure.exception.http_status, status)
            self.assertEqual(failure.exception.request_id, 'req_safe')
            self.assertNotIn('private-secret', str(failure.exception) + repr(adapter.events))
            self.assertEqual(len(seen), 1)

    async def test_unknown_error_code_and_request_id_are_not_echoed(self):
        def handler(request):
            return httpx2.Response(500, json={'error': {'code': 'private-secret', 'message': 'private-secret'},
                                            'request_id': 'private secret with spaces'})
        adapter = self.make(handler)
        with self.assertRaises(BackendError) as failure:
            await adapter.get_project('PRJ-001')
        self.assertEqual(failure.exception.code, 'BACKEND_HTTP_ERROR')
        self.assertIsNone(failure.exception.request_id)
        self.assertNotIn('private-secret', str(failure.exception) + repr(adapter.events))

    async def test_timeout_marks_write_unknown_and_same_key_can_be_reconciled(self):
        seen = []
        def handler(request):
            seen.append(request)
            if len(seen) == 1:
                raise httpx2.ReadTimeout('private-secret', request=request)
            return httpx2.Response(201, json=receipt())
        adapter = self.make(handler, allow_writes=True)
        with self.assertRaises(BackendError) as failure:
            await adapter.create_draft(draft(), idempotency_key='same-logical-operation')
        self.assertTrue(failure.exception.uncertain_write)
        self.assertEqual(failure.exception.code, 'BACKEND_TRANSPORT_ERROR')
        self.assertEqual(len(seen), 1)
        await adapter.create_draft(draft(), idempotency_key='same-logical-operation')
        self.assertEqual(seen[0].content, seen[1].content)
        self.assertEqual(seen[0].headers['idempotency-key'], seen[1].headers['idempotency-key'])
        self.assertNotIn('private-secret', str(failure.exception))

    async def test_redirect_and_malformed_success_are_blocked(self):
        for response in (httpx2.Response(302, headers={'Location': 'https://other.invalid/'}),
                         httpx2.Response(200, content=b'not json'),
                         httpx2.Response(200, content=b'{"data":null,"data":{}}')):
            seen = []
            def handler(request):
                seen.append(request)
                return response
            with self.subTest(status=response.status_code), self.assertRaises(BackendError):
                await self.make(handler).get_project('PRJ-001')
            self.assertEqual(len(seen), 1)

    async def test_real_network_requires_opt_in_and_real_writes_remain_disabled(self):
        with self.assertRaises(BackendError):
            BackendAdapter(base_url='https://backend.invalid', read_token='offline-read', project_ids={'PRJ-001'})
        adapter = BackendAdapter(base_url='https://backend.invalid', read_token='offline-read', write_token='offline-write',
                                 project_ids={'PRJ-001'}, allow_network=True, allow_writes=True)
        self.addAsyncCleanup(adapter.close)
        with self.assertRaises(BackendError) as failure:
            await adapter.create_draft(draft(), idempotency_key='draft-key')
        self.assertEqual(failure.exception.code, 'WRITE_NOT_APPROVED')

    async def test_unsafe_base_and_credential_configuration_are_rejected(self):
        for base in ('http://public.invalid', 'https://user:password@backend.invalid',
                     'https://backend.invalid/?token=value', 'https://backend.invalid/other'):
            with self.subTest(base=base), self.assertRaises(BackendError):
                BackendAdapter(base_url=base, read_token='offline-read', project_ids={'PRJ-001'}, allow_network=True)
        with self.assertRaises(BackendError):
            BackendAdapter(base_url='https://backend.invalid', read_token='same', write_token='same',
                           project_ids={'PRJ-001'}, transport=httpx2.MockTransport(lambda request: None))

    async def test_invalid_header_credential_is_rejected_without_echoing_value(self):
        for credential in ('not-ascii-비밀', 'tab\tsecret', 'null\0secret', ' leading-space'):
            with self.subTest(kind=credential[:3]):
                with self.assertRaises(BackendError) as failure:
                    BackendAdapter(base_url='https://backend.invalid', read_token=credential,
                                   project_ids={'PRJ-001'}, transport=httpx2.MockTransport(lambda request: None))
                self.assertEqual(failure.exception.code, 'INVALID_CONFIGURATION')
                self.assertNotIn(credential, str(failure.exception))

    async def test_b09_approval_summary_requires_corresponding_history(self):
        body = saved_draft()
        body['data']['approval_status'] = 'approved'
        with self.assertRaises(BackendError) as failure:
            await self.make(lambda request: httpx2.Response(200, json=body)).get_draft('DOC-001', project_id='PRJ-001')
        self.assertEqual(failure.exception.code, 'BACKEND_RESPONSE_INVALID')

    async def test_b08_only_accepts_new_draft_version_one_receipt(self):
        for field, value in (('status', 'approved'), ('target_version', 2), ('target_version', True)):
            body = receipt(); body['data'][field] = value
            with self.subTest(field=field, value=value):
                with self.assertRaises(BackendError) as failure:
                    await self.make(lambda request: httpx2.Response(201, json=body), allow_writes=True).create_draft(
                        draft(), idempotency_key='draft-key')
                self.assertTrue(failure.exception.uncertain_write)

    async def test_deeply_nested_response_is_safely_rejected(self):
        content = b'[' * 100000 + b'0' + b']' * 100000
        with self.assertRaises(BackendError) as failure:
            await self.make(lambda request: httpx2.Response(200, content=content)).get_project('PRJ-001')
        self.assertEqual(failure.exception.code, 'BACKEND_RESPONSE_INVALID')


if __name__ == '__main__':
    unittest.main()
