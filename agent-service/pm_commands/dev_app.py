"""Development composition only. No real Backend or paid provider transport."""
import os
from pathlib import Path
from agent_runtime import Principal
from integration.backend import CommonBackendAdapter
from mock_backend import MockBackend
from .backend_reader import CommonProjectReader
from .router import CommandRouter
from .http_api import PMHTTPApp,bearer_authorizer

def create_dev_app(token, *, base_url='https://backend.example.invalid', allowed_origin='http://127.0.0.1:5173', communication=None):
    if getattr(communication,'source',None)=='openai_live':
        raise ValueError('LIVE_NOT_APPROVED_FOR_STEP04')
    mock=MockBackend('missing_shoot_date')
    adapter=CommonBackendAdapter(base_url=base_url,read_token='dev-mock-reader',agent_token='dev-mock-agent',
        project_ids={mock.project_id},transport=mock.transport)
    reader=CommonProjectReader(adapter)
    principal=Principal('local-dev-admin',{mock.project_id},{'pm:command','read','run'})
    app=PMHTTPApp(CommandRouter(reader,communication=communication),authorize=bearer_authorizer(token,principal),allowed_origin=allowed_origin)
    app.mock_backend=mock
    app.close_backend=reader.close
    return app

def from_env():
    token=os.environ.get('P2_PM_DEV_TOKEN')
    if token is None:
        path=Path(__file__).resolve().parents[2]/'.env.pm.local'
        # This explicit dev-only loader accepts exactly one key, never logs its value.
        values={}
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            if not line.strip() or line.lstrip().startswith('#'): continue
            name,sep,value=line.partition('=')
            if not sep or name!='P2_PM_DEV_TOKEN' or name in values: raise ValueError('INVALID_DEV_AUTH_FILE')
            values[name]=value.strip()
        token=values.get('P2_PM_DEV_TOKEN')
    return create_dev_app(token,base_url=os.environ.get('P2_PM_BACKEND_URL','https://backend.example.invalid'),
        allowed_origin=os.environ.get('P2_PM_FRONTEND_ORIGIN','http://127.0.0.1:5173'))
