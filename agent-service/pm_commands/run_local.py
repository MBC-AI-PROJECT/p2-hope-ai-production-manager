"""Synthetic inquiry only. --approve-live requires separate explicit human authorization."""
import argparse
import asyncio
import json
from agent_runtime import Principal
from backend_adapter import BackendAdapter
from mock_backend import MockBackend
from .communication import CommunicationExecutor
from .router import CommandRouter

async def run(args):
    if args.mode == 'openai_live' and not args.approve_live:
        return {'status':'BLOCKED','errors':['LIVE_NOT_APPROVED'],'provider_requests':0}
    mock=MockBackend('missing_shoot_date')
    backend=BackendAdapter(base_url='https://backend.example.invalid',read_token='offline-reader',
        project_ids={mock.project_id},transport=mock.transport)
    try:
        executor=CommunicationExecutor(mode=args.mode,approved=args.approve_live)
        router=CommandRouter(backend,communication=executor)
        principal=Principal('local-authorized-test',{mock.project_id},{'read','run','pm:command'})
        return await router.execute({'project_id':mock.project_id,'instruction_id':'synthetic-live-1',
            'expected_project_revision':mock.project['revision'],'command':'analyze_inquiry'},principal)
    finally:
        await backend.close()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=['deterministic_fake','openai_live'],default='deterministic_fake')
    parser.add_argument('--approve-live',action='store_true')
    args=parser.parse_args()
    result=asyncio.run(run(args))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if result.get('status') == 'REVIEW_REQUIRED' else 1

if __name__ == '__main__':
    raise SystemExit(main())
