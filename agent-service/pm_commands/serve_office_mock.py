"""Launch only the synthetic Office bridge on reserved loopback 8012."""
import argparse
import asyncio
from pathlib import Path
import secrets
import uvicorn
from .office_app import from_env
from .local_http_check import reserve_port

async def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--init-auth',action='store_true')
    if parser.parse_args().init_auth:
        path=Path(__file__).resolve().parents[2]/'.env.pm.office.local'
        try:
            with path.open('x',encoding='utf-8') as f:
                f.write('P2_PM_SERVICE_TOKEN='+secrets.token_urlsafe(48)+'\nP2_PM_ACTOR_HMAC_KEY='+secrets.token_urlsafe(48)+'\n')
            print('Created local Office mock credentials; values not displayed.')
        except FileExistsError: print('Existing Office mock credentials preserved.')
        return
    sock=reserve_port(); app=None
    try:
        app=from_env()
        await uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=8012,access_log=False,log_level='warning')).serve(sockets=[sock])
    finally:
        if app: await app.close()
        sock.close()

if __name__=='__main__': asyncio.run(main())
