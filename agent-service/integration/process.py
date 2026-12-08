"""Bounded JSON-line worker sessions, explicit environment, no shell or network."""
import asyncio
import json
import os
import sys
from uuid import uuid4
from .contracts import IntegrationError, require
from .registry import resolve, SERVICE_ROOT

MAX_FRAME = 1024 * 1024


def worker_environment():
    # Python -I also ignores PYTHON* settings. Do not inherit tokens/proxies/.env.
    return {k: v for k, v in os.environ.items() if k.upper() in {'SYSTEMROOT', 'WINDIR', 'SYSTEMDRIVE'}}


class WorkerSession:
    def __init__(self, agent, *, timeout=20, scope='chain_a'):
        self.spec = resolve(agent, scope=scope)
        self.timeout = timeout
        self.process = None
        self.lock = asyncio.Lock()
        self.closed = False

    async def start(self):
        require(not self.closed, 'SESSION_CLOSED')
        self.process = await asyncio.create_subprocess_exec(
            sys.executable, '-I', '-B', str(SERVICE_ROOT / 'integration/worker.py'), self.spec['agent'], self.spec['scope'],
            cwd=self.spec['cwd'], env=worker_environment(),
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL, limit=MAX_FRAME + 1)
        return self

    async def call(self, method, payload):
        async with self.lock:
            require(self.process is not None and not self.closed, 'SESSION_CLOSED')
            request_id = uuid4().hex
            raw = json.dumps({'id': request_id, 'method': method, 'payload': payload}, allow_nan=False).encode() + b'\n'
            require(len(raw) <= MAX_FRAME, 'FRAME_TOO_LARGE')
            try:
                async with asyncio.timeout(self.timeout):
                    self.process.stdin.write(raw)
                    await self.process.stdin.drain()
                    line = await self.process.stdout.readline()
                require(line and len(line) <= MAX_FRAME, 'WORKER_FRAME_INVALID')
                response = json.loads(line)
                require(response.get('id') == request_id, 'WORKER_CORRELATION_INVALID')
                if 'error' in response:
                    raise IntegrationError(response['error'], state=response.get('state', 'BLOCKED'))
                return response['result']
            except asyncio.CancelledError:
                await self.close()
                raise
            except TimeoutError:
                await self.close()
                raise IntegrationError('WORKER_TIMEOUT', state='OUTCOME_UNKNOWN') from None
            except IntegrationError:
                raise
            except Exception:
                await self.close()
                raise IntegrationError('WORKER_PROTOCOL_ERROR', state='OUTCOME_UNKNOWN') from None

    async def close(self):
        self.closed = True
        if self.process is not None:
            if self.process.returncode is None:
                self.process.kill()
            await self.process.wait()
            if self.process.stdin:
                self.process.stdin.close()
