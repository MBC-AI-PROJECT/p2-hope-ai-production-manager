"""Focused branch-transfer checks. No network, credentials, DB or service start."""
import inspect
import json
import os
from pathlib import Path
import platform
import socket
import sys
import tempfile
import unittest

SERVICE=Path(__file__).resolve().parents[1]
REPO=SERVICE.parent
platform.uname();platform.platform()  # OS metadata before process-deny guard on Windows
for name in list(os.environ):
    if name.startswith(('P2_', 'OPENAI_', 'PG')) or name in ('DATABASE_URL','PYTHONPATH'):
        os.environ.pop(name,None)
OUT=REPO/'.release-local/r1-tests'
OUT.mkdir(parents=True,exist_ok=True)
tempfile.tempdir=str(OUT)
sys.path[:0]=[str(SERVICE),str(SERVICE/'tests')]

def guard(event,args):
    if event in ('subprocess.Popen','os.system','sqlite3.connect'):
        raise RuntimeError('R1_PROCESS_DB_DENIED')
    if event in ('socket.connect','socket.bind','socket.getaddrinfo'):
        if event in ('socket.connect','socket.bind') and any(f.function=='_fallback_socketpair' and f.filename==socket.__file__ for f in inspect.stack()):
            return
        raise RuntimeError('R1_NETWORK_DENIED')
    if event=='open' and not isinstance(args[0],int):
        path=Path(args[0]).resolve();mode=args[1];flags=args[2]
        if path.name.startswith('.env'):raise RuntimeError('R1_ENV_FILE_DENIED')
        writing=(isinstance(mode,str) and any(c in mode for c in 'wax+')) or (isinstance(flags,int) and flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))
        if writing and not path.is_relative_to(OUT.resolve()):raise RuntimeError('R1_SOURCE_WRITE_DENIED')

sys.addaudithook(guard)
names=['test_pm_office_live.OfficeLiveTests.test_'+n for n in (
    'live_wiring_sdk_mock_one_generation','live_input_limit_stops_before_generation',
    'live_provider_failure_no_retry_no_fallback','live_single_inquiry_and_restart_budget_not_reset',
    'live_approval_and_local_key_boundaries','live_invalid_model_output_stops',
    'explicit_live_http_gate_with_mock_sdk_only')]
names.append('test_pm_office_http_reader.HTTPReaderTests.test_bound_reader_roundtrip_and_unchanged_headers')
suite=unittest.defaultTestLoader.loadTestsFromNames(names)
with (OUT/'tests.txt').open('w',encoding='utf-8') as stream:
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
summary={'tests':result.testsRun,'pass':result.testsRun-len(result.failures)-len(result.errors),
         'fail':len(result.failures),'error':len(result.errors),'scope':'BRANCH_TRANSFER_ASGI_SDK_MOCK',
         'real_network':'BLOCKED','live_full_stack':'NOT_TESTED'}
(OUT/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary))
raise SystemExit(0 if result.wasSuccessful() else 1)
