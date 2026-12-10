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

    async def execute_scoped(
        self,request,principal,grant,*,communication=None
    ):
        reader=HTTPMessageReader(grant,self.token,transport=self.transport,clock=self.clock,base_url=self.base_url)
        try:
            selected = self.communication if communication is None else communication
            return await OfficeCommandRouter(
                reader, communication=selected
            ).execute(request,principal)
        finally:
            await reader.close()


def create_office_http_app(service_token,signing_key,reader_service_token,*,transport=None,clock=time.time,
                           base_url=BACKEND_URL,audience=AUDIENCE,communication=None,allow_live=False,
                           multi_run_ledger=None,policy_registry=None,provider_transport=None):
    OfficeAuthorizer(service_token,signing_key)
    if not isinstance(reader_service_token,str) or len(reader_service_token)<32:
        raise ValueError('READER_SERVICE_TOKEN_REQUIRED')
    if reader_service_token==service_token or reader_service_token.encode()==signing_key:
        raise ValueError('DISTINCT_CREDENTIALS_REQUIRED')
    if base_url not in ('http://127.0.0.1:8002','http://127.0.0.1:8003'):
        raise ValueError('READER_ENDPOINT_NOT_ALLOWED')
    authorize=ReaderAuthorizer(
        service_token,signing_key,clock=clock,audience=audience
    )

    if multi_run_ledger is not None:
        from .multi_run_http import MultiRunHTTPApp,UnboundRun

        if communication is not None:
            raise ValueError('MULTI_RUN_EXECUTOR_CONFLICT')

        router=ScopedOfficeRouter(
            reader_service_token,transport=transport,
            clock=clock,base_url=base_url,
            communication=UnboundRun(multi_run_ledger.mode)
        )

        return MultiRunHTTPApp(
            router,authorize=authorize,
            ledger=multi_run_ledger,
            policy_registry=policy_registry,
            provider_transport=provider_transport,
            allow_live=allow_live
        )

    if policy_registry is not None or provider_transport is not None:
        raise ValueError('MULTI_RUN_LEDGER_REQUIRED')

    return PMHTTPApp(
        ScopedOfficeRouter(
            reader_service_token,transport=transport,
            clock=clock,base_url=base_url,communication=communication
        ),
        authorize=authorize,allow_live=allow_live
    )


def _create_from_env(**options):
    try:
        return create_office_http_app(
            os.environ['P2_PM_SERVICE_TOKEN'],
            os.environ['P2_PM_ACTOR_HMAC_KEY'].encode('utf-8'),
            os.environ['P2_OFFICE_READER_SERVICE_TOKEN'],
            audience=os.environ['P2_OFFICE_READER_AUDIENCE'],
            base_url=os.environ.get('P2_OFFICE_READER_BASE_URL',BACKEND_URL),
            **options
        )
    except KeyError:
        raise ValueError('OFFICE_HTTP_AUTH_CONFIGURATION_REQUIRED') from None


def from_env():
    if 'P2_OFFICE_READER_HMAC_KEY' in os.environ:
        raise ValueError('BACKEND_ONLY_READER_KEY_NOT_ALLOWED')

    mode = os.environ.get('P2_PM_MODEL_MODE','deterministic_fake')

    policy = os.environ.get(
        'P2_PM_LIVE_EXECUTION_POLICY','single_experiment'
    )

    if policy not in ('single_experiment','controlled_multi_run'):
        raise ValueError('INVALID_LIVE_EXECUTION_POLICY')

    if policy == 'controlled_multi_run':
        if mode != 'openai_live':
            raise ValueError('MULTI_RUN_MODE_MISMATCH')

        from .multi_run_startup import startup_from_env

        owner, ledger, registry = startup_from_env()

        try:
            app = _create_from_env(
                multi_run_ledger=ledger,
                policy_registry=registry,
                allow_live=True
            )

            ledger.recover_interrupted()
            app.startup_owner = owner

            return app

        except BaseException:
            owner.close()
            raise

    communication = None

    if mode == 'openai_live':
        from .multi_run_startup import legacy_runtime_blocked

        if legacy_runtime_blocked():
            raise ValueError('MULTI_RUN_LEDGER_ALREADY_PROVISIONED')

        from .live_session import approved_executor

        communication = approved_executor()

    elif mode != 'deterministic_fake':
        raise ValueError('OFFICE_RUNTIME_MODE_NOT_SUPPORTED')

    return _create_from_env(
        communication=communication,
        allow_live=mode=='openai_live'
    )
