"""Read-only loopback smoke tests; never print tokens or response bodies."""
import argparse
import getpass
import json
import warnings
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = build_opener(ProxyHandler({}), NoRedirect())
BATCH = 'STEP10A-20261208-V02'


def fetch(port, path, token=None):
    if port not in (8000, 8001) or not path.startswith('/api/v1/'):
        raise ValueError('Only approved loopback API paths are supported')
    headers = {'Accept': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    req = Request(f'http://127.0.0.1:{port}{path}', headers=headers, method='GET')
    try:
        with OPENER.open(req, timeout=15) as response:
            return response.status, json.load(response)
    except HTTPError as exc:
        with exc:
            try:
                return exc.code, json.load(exc)
            except (ValueError, UnicodeError):
                return exc.code, {}


def valid_response(status, body, expected, check):
    if status != expected or not isinstance(body, dict):
        return False
    if status == 200:
        return isinstance(body.get('meta'), dict) and bool(body['meta'].get('request_id')) and check(body.get('data'))
    return isinstance(body.get('error'), dict) and bool(body.get('request_id'))


def items(d):
    return d['items']


def reference_count(port, token, category):
    seen = set()
    cursor = None
    from urllib.parse import urlencode
    for _ in range(20):
        params = {'category': category, 'limit': 100}
        if cursor:
            params['cursor'] = cursor
        status, body = fetch(port, '/api/v1/reference-items?' + urlencode(params), token)
        if not valid_response(status, body, 200, lambda d: isinstance(items(d), list)):
            raise ValueError('Reference page failure')
        data = body['data']
        for row in items(data):
            if row['id'] in seen or row['category'] != category or row['synthetic'] is not False or not row['source']['source_id']:
                raise ValueError('Reference consistency failure')
            seen.add(row['id'])
        cursor = data['next_cursor']
        if not cursor:
            return len(seen)
    raise ValueError('Reference pagination limit exceeded')


def batch_values(d):
    return (d['batch_id'] == BATCH and
            [d[k] for k in ('attempted_count', 'success_count', 'failed_count', 'excluded_count')] == [318, 213, 91, 14] and
            len(d['metrics']) == 4 and
            sorted(m['value'] for m in d['metrics']) == [20, 38, 44, 111] and
            all(m['denominator'] == 213 for m in d['metrics']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, choices=(8000, 8001), default=8000)
    parser.add_argument('--analytics', choices=('off', 'pending', 'approved'), default='off')
    args = parser.parse_args()
    with warnings.catch_warnings():
        warnings.simplefilter('error', getpass.GetPassWarning)
        reader = getpass.getpass('Backend Reader token: ')
        analytics = getpass.getpass('Analytics Reader token: ') if args.analytics != 'off' else None
    if not reader or (args.analytics != 'off' and (not analytics or analytics == reader)):
        parser.error('Distinct nonempty credentials required')
    results = []

    def run(name, path, expected=200, token: str | None = reader, check=lambda d: isinstance(d, dict)):
        try:
            status, body = fetch(args.port, path, token)
            passed = valid_response(status, body, expected, check)
            detail = f'HTTP {status}; expected {expected}'
        except (URLError, OSError, ValueError, TypeError, KeyError, AttributeError):
            passed, detail = False, 'Connection, response or schema check failed'
        results.append(passed)
        print(f'{"PASS" if passed else "FAIL"} {name}: {detail}')

    run('B41', '/api/v1/health', token=None, check=lambda d: d['status'] == 'ok')
    run('B03', '/api/v1/projects?limit=20', check=lambda d: len(items(d)) == 10 and any(p['project_id'] == 'PRJ-001' for p in items(d)))
    run('B04', '/api/v1/projects/PRJ-001', check=lambda d: d['project_id'] == 'PRJ-001' and d['revision'] >= 1)
    run('B13', '/api/v1/rates?as_of=2026-12-08', check=lambda d: len(items(d)) == 20 and all(r['currency'] == 'KRW' for r in items(d)))
    run('B40', '/api/v1/dashboard/summary?mode=demo', check=lambda d: isinstance(d['project_counts'], dict) and 'as_of' in d)
    run('Read no token', '/api/v1/projects', 401, None)
    run('Read unknown project', '/api/v1/projects/P2-SMOKE-NOT-FOUND-20261208', 404)
    run('Read invalid limit', '/api/v1/projects?limit=0', 422)
    for category, expected in [('crew_role', 11), ('equipment_model', 240), ('facility', 24), ('production_type', 8), ('price_observation', 10)]:
        try:
            actual = reference_count(args.port, reader, category)
            passed = actual == expected
            detail = f'{actual}/{expected}'
        except (URLError, OSError, ValueError, TypeError, KeyError, AttributeError):
            passed, detail = False, 'Reference check failed'
        results.append(passed)
        print(f'{"PASS" if passed else "FAIL"} Reference {category}: {detail}')
    if args.analytics != 'off':
        path = '/api/v1/analytics/batches/' + BATCH
        run('Analytics no token', path, 401, None)
        run('Analytics product Reader blocked', path, 403, reader)
        run('Analytics unknown batch', '/api/v1/analytics/batches/P2-SMOKE-NOT-FOUND-20261208', 404, analytics)
        if args.analytics == 'pending':
            run('Analytics pending hidden', path, 404, analytics)
            run('Analytics pending list hidden', '/api/v1/analytics/batches', 200, analytics, lambda d: all(x['batch_id'] != BATCH for x in items(d)))
        else:
            run('Analytics approved detail', path, 200, analytics, batch_values)
            run('Analytics approved list', '/api/v1/analytics/batches', 200, analytics, lambda d: any(x['batch_id'] == BATCH for x in items(d)))
    print(f'{sum(results)} PASS / {len(results)-sum(results)} FAIL; Analytics: {args.analytics}')
    return 0 if all(results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
