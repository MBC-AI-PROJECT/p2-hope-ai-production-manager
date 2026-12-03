"""One unauthenticated HTTPS GET to the public origin; no model/SDK client calls."""
import asyncio
from datetime import datetime, timezone, timedelta
from importlib.metadata import version
import json
import logging
import os
from pathlib import Path
import socket
import ssl
import sys
import time

import httpx2


async def main():
    for name in ('openai', 'httpx2', 'httpcore2'):
        logging.getLogger(name).setLevel(logging.CRITICAL + 1)
    report = {
        'scope': 'UNAUTHENTICATED CONNECTIVITY ONLY; no LLM/API credential transmission',
        'time_kst': datetime.now(timezone(timedelta(hours=9))).isoformat(),
        'python': sys.version.split()[0],
        'versions': {name: version(name) for name in ('openai', 'httpx2', 'httpcore2', 'pydantic', 'truststore')},
        'process_environment_presence': {name: 'SET' if os.environ.get(name) else 'UNSET' for name in (
            'OPENAI_API_KEY', 'OPENAI_BASE_URL', 'HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'NO_PROXY',
            'SSL_CERT_FILE', 'SSL_CERT_DIR', 'REQUESTS_CA_BUNDLE', 'CURL_CA_BUNDLE')},
        'adapter_base_url': 'https://api.openai.com/v1',
        'probe_url': 'https://api.openai.com/',
        'trust_env': False, 'verify': True, 'follow_redirects': False,
        'credentials_sent': False, 'model_requests': 0, 'timeout_seconds': 5,
    }
    # DNS resolution only; no host addresses or private proxy settings logged.
    try:
        addresses = await asyncio.wait_for(asyncio.get_running_loop().getaddrinfo(
            'api.openai.com', 443, type=socket.SOCK_STREAM), timeout=5)
        report['dns'] = {'status': 'PASS', 'answer_count': len(addresses)}
    except Exception as exc:
        report['dns'] = {'status': 'FAIL', 'exception_type': type(exc).__name__}
    started = time.monotonic()
    try:
        # HTTPX2 default SSL on Windows uses OS truststore, matching the Adapter.
        # No environment proxy, auth, cookies, SDK default headers or API resource.
        async with httpx2.AsyncClient(trust_env=False, verify=True, follow_redirects=False, timeout=5) as client:
            async with client.stream('GET', report['probe_url']) as response:
                assert 'authorization' not in response.request.headers
                assert 'proxy-authorization' not in response.request.headers
                report['https'] = {'status': 'PASS', 'http_status': response.status_code,
                                   'meaning': 'Verified TLS and HTTP response only; not model access or authentication'}
    except Exception as exc:
        # No exception messages/URLs/headers/body/certificate details.
        known = (httpx2.ConnectError, httpx2.ConnectTimeout, httpx2.ReadTimeout,
                 httpx2.ReadError, httpx2.ProxyError, ssl.SSLCertVerificationError,
                 ssl.SSLError, socket.gaierror, OSError, TimeoutError, AssertionError)
        chain, seen, current = [], set(), exc
        while current is not None and id(current) not in seen and len(chain) < 6:
            seen.add(id(current))
            chain.append(type(current).__name__ if type(current) in known else 'OtherException')
            current = current.__cause__ or (None if current.__suppress_context__ else current.__context__)
        report['https'] = {'status': 'FAIL', 'exception_types': chain}
    report['https']['elapsed_ms'] = round((time.monotonic() - started) * 1000)
    Path(__file__).with_name('connection.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    asyncio.run(main())
