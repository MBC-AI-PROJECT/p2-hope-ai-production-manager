"""Private native worker protocol. Started only by the allowlisted launcher."""
import asyncio
import contextlib
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def deny_external(event, args):
    if event in {'socket.connect', 'socket.bind', 'socket.getaddrinfo', 'subprocess.Popen', 'os.system'}:
        raise RuntimeError('OFFLINE_WORKER_EXTERNAL_IO_DENIED')


async def main():
    sys.addaudithook(deny_external)
    from integration.native import NativeAdapter
    from integration.contracts import IntegrationError
    from integration.process import MAX_FRAME
    adapter = NativeAdapter(sys.argv[1], scope=sys.argv[2] if len(sys.argv) > 2 else 'chain_a')
    while True:
        line = sys.stdin.buffer.readline(MAX_FRAME + 1)
        if not line:
            return
        request_id = None
        try:
            if len(line) > MAX_FRAME:
                return
            request = json.loads(line)
            request_id = request['id']
            with contextlib.redirect_stdout(sys.stderr):
                result = await adapter.call(request['method'], request['payload'])
            response = {'id': request_id, 'result': result}
        except IntegrationError as exc:
            response = {'id': request_id, 'error': exc.code, 'state': exc.state}
        except Exception:
            response = {'id': request_id, 'error': 'NATIVE_EXECUTION_ERROR', 'state': 'BLOCKED'}
        raw = json.dumps(response, ensure_ascii=True, allow_nan=False).encode() + b'\n'
        if len(raw) > MAX_FRAME:
            raw = json.dumps({'id': request_id, 'error': 'OUTPUT_LIMIT'}).encode() + b'\n'
        sys.stdout.buffer.write(raw)
        sys.stdout.buffer.flush()


if __name__ == '__main__':
    asyncio.run(main())
