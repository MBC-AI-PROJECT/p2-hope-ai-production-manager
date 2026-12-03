"""Unauthenticated API routing probe. No model request, no SDK, no credentials."""
import asyncio
import json
import logging
from pathlib import Path
import httpx2


async def main():
    for name in ('httpx2', 'httpcore2'):
        logging.getLogger(name).setLevel(logging.CRITICAL + 1)
    report = {'url': 'https://api.openai.com/v1/models', 'method': 'GET',
              'credentials_sent': False, 'model_requests': 0, 'verify': True, 'trust_env': False,
              'follow_redirects': False, 'timeout_seconds': 5}
    try:
        async with httpx2.AsyncClient(trust_env=False, verify=True, follow_redirects=False, timeout=5) as client:
            async with client.stream('GET', report['url']) as response:
                assert 'authorization' not in response.request.headers
                assert 'proxy-authorization' not in response.request.headers
                report.update(status='PASS', http_status=response.status_code,
                              meaning='HTTP reachability only. No model access or key validation performed.')
    except Exception as exc:
        report.update(status='FAIL', exception_type=type(exc).__name__)
    Path(__file__).with_name('api-reachability.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    asyncio.run(main())
