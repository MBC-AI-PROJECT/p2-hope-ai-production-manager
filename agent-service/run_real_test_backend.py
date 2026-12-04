"""Local interactive TEST runner: Fake model + real TEST Backend, never paid LLM.

Run in a real local terminal. Uses the official launcher and hidden prompts.
No credentials, SQL writes, or user-supplied verification manifests are persisted.
"""
import argparse
import ast
import asyncio
from datetime import datetime
import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import subprocess
import time
import warnings
from zoneinfo import ZoneInfo

import httpx2
from agent_runtime import Principal
from agent_service import AgentService
from backend_adapter import BackendAdapter
from test_backend_policy import BACKEND_HEAD, TEST_ORIGIN, TestBackendPolicy

ROOT = Path(__file__).resolve().parent


def hidden(prompt):
    with warnings.catch_warnings():
        warnings.simplefilter('error', getpass.GetPassWarning)
        return getpass.getpass(prompt)


def checked(command, *, cwd, env=None, timeout=30):
    result = subprocess.run(command,cwd=cwd,env=env,capture_output=True,text=True,
                            encoding='utf-8',errors='replace',timeout=timeout)
    if result.returncode:
        raise RuntimeError('LOCAL_CHECK_FAILED')
    return result.stdout


def verify_checkout(path):
    head = checked(['git','rev-parse','HEAD'],cwd=path).strip()
    if head != BACKEND_HEAD:
        raise RuntimeError('BACKEND_HEAD_MISMATCH')
    # Windows checkout may expose CRLF-only CSV differences. No content changes allowed.
    checked(['git','diff','--exit-code','--ignore-space-at-eol','HEAD','--'],cwd=path)
    return head


def database_snapshot(path, env):
    return json.loads(checked([str(path/'.venv/Scripts/python.exe'),'-B',str(ROOT/'inspect_test_database.py')],
                              cwd=path,env=env))


def token_pair():
    read = hidden('Agent: repeat the TEST READ token: ')
    write = hidden('Agent: repeat the TEST AGENT token: ')
    if min(len(read),len(write)) < 32 or read == write:
        raise RuntimeError('INVALID_TOKEN_PAIR')
    return read, write


def generate_local_tokens():
    return 'read_' + secrets.token_urlsafe(32), 'agent_' + secrets.token_urlsafe(32)


def start_with_local_tokens(path, password, tokens):
    """Send credentials down a private stdin pipe, never on the command line."""
    shell = shutil.which('pwsh.exe') or 'powershell.exe'
    launcher = subprocess.Popen(
        [shell, '-NoProfile', '-NonInteractive', '-File', str(ROOT / 'local_test_launcher_input.ps1')],
        cwd=path, stdin=subprocess.PIPE,
    )
    try:
        with launcher.stdin:
            packet = dict(password=password, read=tokens[0], write=tokens[1])
            launcher.stdin.write(json.dumps(packet, ensure_ascii=True).encode('ascii') + b'\n')
    except BaseException:
        if launcher.poll() is None:
            launcher.kill()
        launcher.wait()
        raise
    return launcher


SERVER_ARGUMENTS = ['-B', '-m', 'uvicorn', 'backend.main:app', '--host', '127.0.0.1', '--port', '8000']


def matches_server_process(image, command, expected_executable):
    if not image or not command or not expected_executable:
        return False
    # The official launcher passes only these simple arguments after the quoted Windows path.
    parsed = re.fullmatch(r'\s*(?:"([^"]+)"|([^\s"]+))\s+(.+?)\s*', command)
    if not parsed or parsed[3].split() != SERVER_ARGUMENTS:
        return False
    expected = os.path.normcase(os.path.normpath(expected_executable))
    return all(os.path.normcase(os.path.normpath(value)) == expected
               for value in (image, parsed[1] or parsed[2]))


def official_python_chain(process, venv_python, base_python):
    image = process['server_path']
    command = process['command_line']
    if matches_server_process(image, command, venv_python):
        return True
    parent = process.get('python_parent')
    return (isinstance(parent, dict)
            and matches_server_process(image, command, base_python)
            and matches_server_process(parent.get('image'), parent.get('command'), venv_python))


async def execute_run(path, env, launcher, report, tokens=None):
    read, write = tokens if tokens is not None else token_pair()
    async with httpx2.AsyncClient(base_url=TEST_ORIGIN,trust_env=False,follow_redirects=False,timeout=10) as probe:
        health = await probe.get('/api/v1/health')
        initial = await probe.get('/api/v1/projects/PRJ-001',headers={'Authorization':'Bearer '+read})
        if health.status_code != 200 or initial.status_code != 200:
            raise RuntimeError('BACKEND_READ_NOT_READY')
        project = initial.json()['data']
        if project['revision'] != 1 or project['synthetic'] is not True:
            raise RuntimeError('INITIAL_PROJECT_REVIEW_REQUIRED')
        report['health_status'] = health.status_code

    venv_python = path / '.venv/Scripts/python.exe'
    report['identity_check'] = 'worktree_python'
    base_python = json.loads(checked([str(venv_python), '-I', '-B', '-c',
        'import json, sys; print(json.dumps(sys._base_executable))'], cwd=path))

    def verifier():
        report['identity_check'] = 'launcher_and_checkout'
        if launcher.poll() is not None:
            raise RuntimeError('LAUNCHER_EXITED')
        verify_checkout(path)
        report['identity_check'] = 'listener_and_launcher_ancestry'
        process = json.loads(checked(['powershell.exe','-NoProfile','-File',str(ROOT/'inspect_test_process.ps1'),
            '-LauncherProcessId',str(launcher.pid)],cwd=ROOT))
        report['identity_check'] = 'python_process_chain'
        if not official_python_chain(process, venv_python, base_python):
            raise RuntimeError('SERVER_PATH_MISMATCH')
        process.pop('command_line')
        process.pop('python_parent', None)
        report['identity_check'] = 'test_database_snapshot'
        snapshot = database_snapshot(path,env)
        report['identity_check'] = 'server_postgres_connection'
        ports = set(process.pop('database_client_ports'))
        if not ports or not any(row['client_port'] in ports and row['datname']=='p2_production_manager_test'
                               and row['usename']=='p2_backend' for row in snapshot['connections']):
            raise RuntimeError('SERVER_DATABASE_NOT_VERIFIED')
        report['identity_check'] = 'test_agent_principal'
        principal = snapshot['principal']
        return dict(process,base_url=TEST_ORIGIN,database=snapshot['database'],database_user=snapshot['database_user'],
            schema=snapshot['schema'],app_mode='demo',principal_id=principal['id'],principal_active=principal['active'],
            principal_role=principal['role'],principal_kind=principal['kind'],backend_head=BACKEND_HEAD,worktree=str(path),
            database_connection_verified=True,launcher_environment_verified=True)

    policy = TestBackendPolicy(opt_in=True,verifier=verifier,project_ids={'PRJ-001'})
    report['server_identity'] = verifier()
    report['identity_check'] = 'verified'
    before = database_snapshot(path,env)
    report['before'] = before
    backend = BackendAdapter(base_url=TEST_ORIGIN,read_token=read,write_token=write,project_ids={'PRJ-001'},
        principal_id='DEMO-AGENT',allow_network=True,allow_writes=True,test_write_policy=policy)
    lost = False
    wire = []
    async def controlled_response_loss(response):
        nonlocal lost
        if response.request.method == 'POST' and response.request.url.path == '/api/v1/email-drafts':
            await response.aread()
            wire.append(dict(http_status=response.status_code,
                key=response.request.headers.get('Idempotency-Key'),
                body_hash=hashlib.sha256(response.request.content).hexdigest()))
            if response.status_code == 201 and not lost:
                lost = True
                raise httpx2.ReadError('Controlled response loss for TEST idempotency verification',request=response.request)
    backend._client.event_hooks['response'].append(controlled_response_loss)
    try:
        service = AgentService(backend,test_write_policy=policy,total_seconds=300)
        principal = Principal('local-test-operator',{'PRJ-001'},{'read','run','write'})
        request = dict(project_id='PRJ-001',workflow='intake',mode='demo',expected_project_revision=project['revision'])
        accepted = await service.start(request,principal,'local-test-'+report['timestamp'])
        run_id = accepted['data']['run_id']
        report['run_id'] = run_id
        await service.execute(run_id)
        result = (await service.get(run_id,principal))['data']
        report['initial_run'] = dict(snapshot=result,diagnostics=await service.diagnostics(run_id,principal))
        if lost and result['stage']=='draft_store' and result['errors'][0]['code']=='BACKEND_TRANSPORT_ERROR':
            child = await service.retry(run_id,dict(failed_stage='draft_store',expected_revision=result['revision']),
                                        principal,'reconcile-'+report['timestamp'])
            run_id = child['data']['run_id']
            report['retry_run_id'] = run_id
            await service.execute(run_id)
            result = (await service.get(run_id,principal))['data']
        report['snapshot'] = result
        report['diagnostics'] = await service.diagnostics(run_id,principal)
        report['checkpoints'] = service.store.get(run_id)['checkpoints']
        report['project_after'] = await backend.get_project('PRJ-001')
        report['b08_wire_requests'] = wire
        report['b08_same_key_body_replay'] = len(wire)==2 and wire[0]==wire[1] and wire[0]['http_status']==201
        if not report['b08_same_key_body_replay']:
            raise RuntimeError('B08_REPLAY_NOT_VERIFIED')
        stages = {item['stage']:item for item in result['stage_results']}
        if stages.get('draft_lookup',{}).get('summary') != 'B09_MATCHED':
            raise RuntimeError('B09_NOT_VERIFIED')
        lookup = report['checkpoints']['draft_lookup']['response']['data']
        if lookup['approval_status'] is not None or lookup['approval_history']:
            raise RuntimeError('UNEXPECTED_APPROVAL')
    finally:
        await backend.close()
    after = database_snapshot(path,env)
    report['after'] = after
    differences = {name:after['counts'][name]-count for name,count in before['counts'].items()}
    report['row_deltas'] = differences
    for name, rows in before['row_hashes'].items():
        for key, digest in rows.items():
            if name == 'project' and key == '["PRJ-001"]':
                continue
            if after['row_hashes'][name].get(key) != digest:
                raise RuntimeError('EXISTING_DATA_CHANGED')
    for name, delta in differences.items():
        if name not in {'audit_log','idempotency_record','email_draft','document_version'} and delta:
            raise RuntimeError('UNEXPECTED_ROWS_CHANGED')
    if differences['email_draft'] != 1 or differences['approval'] or differences['send_record']:
        raise RuntimeError('DRAFT_APPROVAL_SEND_INVARIANT_FAILED')
    audits = [row for row in after['audit'] if row not in before['audit']]
    if not audits or any(row['actor_id']!='DEMO-AGENT' for row in audits):
        raise RuntimeError('AUDIT_ACTOR_MISMATCH')
    action_for = {'B07':'project.requirements.update','B08':'email_draft.create'}
    events = report['initial_run']['diagnostics']['backend_events'] + report['diagnostics']['backend_events']
    for event in events:
        if event['operation'] in action_for and event['result']=='success':
            if not any(row['request_id']==event['request_id'] and row['action']==action_for[event['operation']]
                       for row in audits):
                raise RuntimeError('AUDIT_REQUEST_MISMATCH')
    report['new_audit'] = audits
    report['status'] = 'REVIEW_REQUIRED'
    report['reason'] = 'Inspect per-stage evidence; full intake remains WORKFLOW_REVIEW_REQUIRED. B07 may be correctly skipped.'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--backend-worktree',type=Path,required=True)
    parser.add_argument('--enable-real-test-writes',action='store_true')
    parser.add_argument('--generate-test-tokens', action='store_true',
                        help='Generate fresh tokens and supply the official TEST launcher privately.')
    args = parser.parse_args()
    if not args.enable_real_test_writes:
        parser.error('Explicit --enable-real-test-writes is required')
    path = args.backend_worktree.resolve()
    verify_checkout(path)
    with socket.socket() as check:
        if check.connect_ex(('127.0.0.1',8000)) == 0:
            raise RuntimeError('PORT_8000_OCCUPIED_DO_NOT_STOP_OTHER_SERVER')
    timestamp = datetime.now(ZoneInfo('Asia/Seoul')).strftime('%Y%m%dT%H%M%S%f')
    output = ROOT/'evidence'/('real-test-backend-'+timestamp)
    output.mkdir(parents=True,exist_ok=False)
    report = dict(timestamp=timestamp,classification='C',model='FAKE MODEL + REAL TEST BACKEND',
        status='NOT_TESTED',backend_head=BACKEND_HEAD,backend_worktree=str(path),
        agent_head=checked(['git','rev-parse','HEAD'],cwd=ROOT).strip(),paid_llm='NOT_TESTED')
    env = dict(os.environ,P2_API_DATABASE='p2_production_manager_test',APP_MODE='demo',PYTHONIOENCODING='utf-8')
    env['P2_DB_PASSWORD'] = hidden('TEST p2_backend DB password (preparation/read-only audit): ')
    launcher = None
    started = time.monotonic()
    try:
        python = str(path/'.venv/Scripts/python.exe')
        command = [python,'-B','-m','backend.db.prepare_test']
        preview = ast.literal_eval(checked(command,cwd=path,env=env))
        report['dry_run'] = preview
        if preview['database']!='p2_production_manager_test' or preview['schema']!='public':
            raise RuntimeError('PREPARATION_TARGET_MISMATCH')
        baseline = dict(client=10,project=10,email=10,rate=20,source=5,chunk=5,principal=1)
        if set(preview['planned']) != set(baseline) or any(
                type(v) is not int or not 0<=v<=baseline[k] for k,v in preview['planned'].items()):
            raise RuntimeError('PREPARATION_BASELINE_MISMATCH')
        if any(preview['planned'].values()) or preview['revision_before']!='0003_production_plan':
            report['apply'] = ast.literal_eval(checked(command+['--apply','--confirm','PREPARE p2_production_manager_test'],
                                                       cwd=path,env=env,timeout=60))
        tokens = None
        if args.generate_test_tokens:
            tokens = generate_local_tokens()
            print('Starting the official TEST backend with local, one-run tokens.', flush=True)
            launcher = start_with_local_tokens(path, env['P2_DB_PASSWORD'], tokens)
        else:
            print('Official launcher will now ask for DB password, READ token and AGENT token.')
            launcher = subprocess.Popen(['powershell.exe','-NoProfile','-File',str(path/'scripts/run_test_backend.ps1')],cwd=path)
        deadline = time.monotonic()+300
        while time.monotonic()<deadline:
            if launcher.poll() is not None:
                raise RuntimeError('OFFICIAL_LAUNCHER_FAILED')
            with socket.socket() as check:
                if check.connect_ex(('127.0.0.1',8000))==0:
                    break
            time.sleep(.25)
        else:
            raise RuntimeError('SERVER_START_TIMEOUT')
        asyncio.run(execute_run(path,env,launcher,report,tokens))
    except (Exception,KeyboardInterrupt) as exc:
        report['status']='REVIEW_REQUIRED'
        # Never persist arbitrary exceptions which may contain credentials.
        report['failure_type']=type(exc).__name__
        print('Stopped safely. Inspect the report and local prerequisites; credentials were not logged.')
        if 'identity_check' in report:
            print('Last server identity check:', report['identity_check'])
    finally:
        if launcher is not None and launcher.poll() is None:
            subprocess.run(['taskkill','/PID',str(launcher.pid),'/T','/F'],capture_output=True)
            launcher.wait(timeout=15)
        env.pop('P2_DB_PASSWORD',None)
        report['elapsed_seconds']=round(time.monotonic()-started,3)
        (output/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
        print('Evidence:',output/'report.json')
    return 0 if 'after' in report and 'failure_type' not in report else 1


if __name__ == '__main__':
    raise SystemExit(main())
