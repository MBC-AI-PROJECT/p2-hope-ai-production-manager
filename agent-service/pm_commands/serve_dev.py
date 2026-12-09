"""Manual loopback development server. Never starts presentation/backend/LLM services."""
import argparse
import asyncio
from pathlib import Path
import secrets
import uvicorn
from .dev_app import from_env
from .local_http_check import reserve_port

async def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--init-auth',action='store_true')
    args=parser.parse_args()
    if args.init_auth:
        path=Path(__file__).resolve().parents[2]/'.env.pm.local'
        try:
            with path.open('x',encoding='utf-8') as file:
                file.write('# Local dev API token; never commit or print.\nP2_PM_DEV_TOKEN='+secrets.token_urlsafe(32)+'\n')
            print('Created ignored .env.pm.local; token value is not displayed.')
        except FileExistsError:
            print('Existing .env.pm.local preserved.')
        return
    sock=reserve_port()  # Fails if 8012 is occupied; never stops an existing process.
    app=None
    try:
        app=from_env()
        config=uvicorn.Config(app,host='127.0.0.1',port=8012,access_log=False,log_level='warning')
        await uvicorn.Server(config).serve(sockets=[sock])
    finally:
        if app: await app.close()
        sock.close()

if __name__=='__main__': asyncio.run(main())
