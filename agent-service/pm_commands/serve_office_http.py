"""Approved 8012 HTTP reader runtime. Start only after QA environment handover."""
import asyncio
import uvicorn
from .local_http_check import reserve_port
from .office_http_app import from_env


async def main():
    # No CLI worker count/reload, no model selector, no environment initialization.
    app=None
    sock=None

    try:
        sock=reserve_port()
        app=from_env()

        await uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=8012,
                            access_log=False,log_level='warning',workers=1)).serve(sockets=[sock])
    finally:
        try:
            if app is not None:
                await app.close()
        finally:
            if sock is not None:
                sock.close()


if __name__=='__main__':asyncio.run(main())
