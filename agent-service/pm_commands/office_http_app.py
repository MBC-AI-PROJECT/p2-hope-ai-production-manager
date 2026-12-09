"""Real Office HTTP reads, deterministic Fake LLM, process-local single worker."""
import os
import time
from .office_auth import OfficeAuthorizer
from .office_adapter import OfficeCommandRouter,OFFICE_REQUEST_SCHEMA
from .office_reader_http import ReaderAuthorizer,HTTPMessageReader,BACKEND_URL,AUDIENCE
from .http_api import PMHTTPApp


class ScopedOfficeRouter:
    request_schema=OFFICE_REQUEST_SCHEMA
    _source='deterministic_fake'

    def __init__(self,reader_token,*,transport=None,clock=time.time,base_url=BACKEND_URL,communication=None):
        self.token,self.transport,self.clock=reader_token,transport,clock
        self.base_url=base_url
        self.communication=communication
        self._source=getattr(communication,'source','deterministic_fake')

    async def execute_scoped(self,request,principal,grant):
        reader=HTTPMessageReader(grant,self.token,transport=self.transport,clock=self.clock,base_url=self.base_url)
        try:
            return await OfficeCommandRouter(reader,communication=self.communication).execute(request,principal)
        finally:
            await reader.close()


def create_office_http_app(service_token,signing_key,reader_service_token,*,transport=None,clock=time.time,
                           base_url=BACKEND_URL,audience=AUDIENCE,communication=None,allow_live=False):
    OfficeAuthorizer(service_token,signing_key)
    if not isinstance(reader_service_token,str) or len(reader_service_token)<32:
        raise ValueError('READER_SERVICE_TOKEN_REQUIRED')
    if reader_service_token==service_token or reader_service_token.encode()==signing_key:
        raise ValueError('DISTINCT_CREDENTIALS_REQUIRED')
    if base_url not in ('http://127.0.0.1:8002','http://127.0.0.1:8003'):
        raise ValueError('READER_ENDPOINT_NOT_ALLOWED')
    return PMHTTPApp(ScopedOfficeRouter(reader_service_token,transport=transport,clock=clock,base_url=base_url,communication=communication),
                     authorize=ReaderAuthorizer(service_token,signing_key,clock=clock,audience=audience),allow_live=allow_live)


def from_env():
    # Process-only loading. Reader HMAC signing key belongs exclusively to Backend.
    if 'P2_OFFICE_READER_HMAC_KEY' in os.environ:
        raise ValueError('BACKEND_ONLY_READER_KEY_NOT_ALLOWED')
    mode=os.environ.get('P2_PM_MODEL_MODE','deterministic_fake')
    communication=None
    if mode=='openai_live':
        from .live_session import approved_executor
        communication=approved_executor()
    elif mode!='deterministic_fake':
        raise ValueError('OFFICE_RUNTIME_MODE_NOT_SUPPORTED')
    try:
        return create_office_http_app(os.environ['P2_PM_SERVICE_TOKEN'],
            os.environ['P2_PM_ACTOR_HMAC_KEY'].encode('utf-8'),os.environ['P2_OFFICE_READER_SERVICE_TOKEN'],
            audience=os.environ['P2_OFFICE_READER_AUDIENCE'],
            base_url=os.environ.get('P2_OFFICE_READER_BASE_URL',BACKEND_URL),communication=communication,allow_live=mode=='openai_live')
    except KeyError: raise ValueError('OFFICE_HTTP_AUTH_CONFIGURATION_REQUIRED') from None
