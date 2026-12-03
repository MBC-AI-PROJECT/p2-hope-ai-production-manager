"""Foreground loopback FE rehearsal: Fake Model + in-memory Mock HTTP Backend.

No credential environment, .env, real LLM or real Backend is read or used.
All run/draft data is process-local and is lost at shutdown. G01/G02/G03 remain
the existing REVIEW_REQUIRED proposal, not an approved common API contract.
"""
import argparse
import asyncio
import contextlib
import json
from uuid import uuid4

from agent_http import AgentASGIApp, TokenAuthenticator
from agent_runtime import MemoryRunStore, Principal, ServiceError
from agent_service import AgentService
from backend_adapter import BackendAdapter
from mock_backend import MockBackend
from model_adapter import FakeInquiryModel


PUBLIC_DEMO_TOKEN = 'offline-user-placeholder'
DEFAULT_ORIGINS = ('http://localhost:5173', 'http://127.0.0.1:5173')
MAX_RUNS = 100


class QueuedAgentService(AgentService):
    """One lifespan-owned worker; the core service still controls each run.

    The queue and MemoryRunStore share the same capacity. A successful core
    start/retry can therefore always enqueue its unique run without creating
    an accepted-but-unscheduled run due to queue saturation. No eviction or
    durable restart semantics are implied.
    """

    def __init__(self, backend):
        super().__init__(backend, model_factory=FakeInquiryModel,
                         store=MemoryRunStore(max_runs=MAX_RUNS), enable_mock_writes=True)
        self._queue = asyncio.Queue(maxsize=MAX_RUNS)
        self._scheduled = set()
        self._admission = asyncio.Lock()
        self.worker = None
        self.accepting = False
        self.closed = False
        self.worker_error = None
        self.executed_count = 0

    async def startup(self):
        if self.closed or self.worker is not None:
            raise RuntimeError('Offline server lifecycle already used')
        self.worker = asyncio.create_task(self._work(), name='offline-agent-worker')
        self.accepting = True

    @property
    def available(self):
        return (self.accepting and not self.closed and self.worker_error is None
                and self.worker is not None and not self.worker.done())

    def _discard_pending(self):
        # No await: balance only items still waiting, never the active item
        # whose task_done() belongs to the worker's finally block.
        while not self._queue.empty():
            self._queue.get_nowait()
            self._queue.task_done()

    async def _work(self):
        while True:
            run_id = await self._queue.get()
            try:
                await self.execute(run_id)
                self.executed_count += 1
            except asyncio.CancelledError:
                self.accepting = False
                if not self.closed:
                    self.worker_error = 'WORKER_STOPPED'
                self._discard_pending()
                raise
            except Exception:
                # Do not print an exception, request contents or credentials.
                # The core execute() normally converts failures into snapshots.
                self.worker_error = 'WORKER_STOPPED'
                self.accepting = False
                self._discard_pending()
                return
            finally:
                self._queue.task_done()

    def _schedule(self, result):
        # Core retry() can await the execution lock while the worker fails.
        # Recheck *after* that await, before exposing a queued HTTP 202. Core
        # records created during this race remain inaccessible in the stopped
        # in-memory host; restart discards them, not a durable resume workflow.
        if not self.available:
            raise ServiceError('SERVICE_UNAVAILABLE', 503)
        run_id = result['data']['run_id']
        if run_id not in self._scheduled:
            self._queue.put_nowait(run_id)
            self._scheduled.add(run_id)
        return result

    async def start(self, request, principal, idempotency_key):
        async with self._admission:
            if not self.available:
                raise ServiceError('SERVICE_UNAVAILABLE', 503)
            return self._schedule(await super().start(request, principal, idempotency_key))

    async def retry(self, run_id, request, principal, idempotency_key):
        async with self._admission:
            if not self.available:
                raise ServiceError('SERVICE_UNAVAILABLE', 503)
            return self._schedule(await super().retry(run_id, request, principal, idempotency_key))

    async def wait_idle(self):
        """For controlled offline tests, never exposed as an HTTP endpoint."""
        await self._queue.join()

    async def shutdown(self):
        async with self._admission:
            if self.closed:
                return
            self.accepting = False
            self.closed = True
        try:
            if self.worker is not None:
                self.worker.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await self.worker
        finally:
            # Queued, unstarted work is discarded with this in-memory host.
            self._discard_pending()
            await self.backend.close()


class OfflineAgentServer:
    def __init__(self, scenario, allowed_origins):
        self.mock = MockBackend(scenario)
        self.scenario = scenario
        self.principal = Principal('demo-operator', frozenset({self.mock.project_id}),
                                   frozenset({'read', 'run', 'write'}))
        # Validate CORS before constructing a client, so invalid configuration
        # cannot leak an unclosed client.
        self.http = AgentASGIApp(None, TokenAuthenticator({PUBLIC_DEMO_TOKEN: self.principal}),
                                 allowed_origins=allowed_origins)
        self.backend = BackendAdapter(base_url='https://backend.example.invalid',
            read_token='offline-read-placeholder', write_token='offline-write-placeholder',
            project_ids={self.mock.project_id}, transport=self.mock.transport, allow_writes=True)
        self.service = QueuedAgentService(self.backend)
        self.http.service = self.service
        self.request = {'project_id': self.mock.project_id, 'workflow': 'intake', 'mode': 'demo',
                        'expected_project_revision': self.mock.project['revision']}

    async def startup(self):
        await self.service.startup()

    async def shutdown(self):
        await self.service.shutdown()

    async def __call__(self, scope, receive, send):
        if scope['type'] == 'lifespan':
            while True:
                event = await receive()
                if event['type'] == 'lifespan.startup':
                    try:
                        await self.startup()
                    except Exception:
                        await self.shutdown()
                        await send({'type': 'lifespan.startup.failed', 'message': 'Offline host startup failed'})
                        return
                    await send({'type': 'lifespan.startup.complete'})
                elif event['type'] == 'lifespan.shutdown':
                    await self.shutdown()
                    await send({'type': 'lifespan.shutdown.complete'})
                    return
        elif scope['type'] == 'http':
            if not self.service.available:
                await AgentASGIApp._send(send, 503, {
                    'error': {'code': 'SERVICE_UNAVAILABLE', 'message': 'Offline host is unavailable.', 'details': {}},
                    'request_id': 'req_' + uuid4().hex})
                return
            await self.http(scope, receive, send)


def create_app(*, scenario='normal_inquiry', allowed_origins=DEFAULT_ORIGINS):
    return OfflineAgentServer(scenario, allowed_origins)


def _port(value):
    try:
        port = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError('Port must be an integer between 1 and 65535') from None
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError('Port must be between 1 and 65535')
    return port


def parser():
    result = argparse.ArgumentParser(description=__doc__, epilog=(
        'HTTP authentication uses the public synthetic placeholder: Bearer offline-user-placeholder. '
        'This is not a production credential. Bind is fixed to 127.0.0.1; stop with Ctrl+C.'))
    result.add_argument('--scenario', choices=('normal_inquiry', 'missing_shoot_date'), default='normal_inquiry')
    result.add_argument('--port', type=_port, default=8010)
    result.add_argument('--allow-origin', action='append', help=(
        'Exact FE origin, repeatable. Defaults to http://localhost:5173 and http://127.0.0.1:5173. No wildcard.'))
    return result


def main():
    args = parser().parse_args()
    try:
        import uvicorn
    except ImportError:
        print('Uvicorn is not installed in this Python environment. Use the pinned agent-service requirements.')
        return 1
    try:
        app = create_app(scenario=args.scenario,
                         allowed_origins=args.allow_origin if args.allow_origin is not None else DEFAULT_ORIGINS)
    except ValueError:
        print('Invalid offline server configuration.')
        return 2
    print(json.dumps({'scope': 'FAKE MODEL + MOCK HTTP BACKEND', 'contract_status': 'REVIEW_REQUIRED',
        'base_url': f'http://127.0.0.1:{args.port}', 'scenario': args.scenario, 'request': app.request,
        'allowed_origins': sorted(app.http.allowed_origins), 'max_runs': MAX_RUNS,
        'llm_called': False, 'backend_called': False, 'writes_performed': False,
        'storage': 'in-memory only; cleared on shutdown'}, ensure_ascii=True), flush=True)
    uvicorn.run(app, host='127.0.0.1', port=args.port, loop='asyncio', http='h11', ws='none',
                lifespan='on', access_log=False, proxy_headers=False, workers=1,
                reload=False, timeout_graceful_shutdown=5)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
