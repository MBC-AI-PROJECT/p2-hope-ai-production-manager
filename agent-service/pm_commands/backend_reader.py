"""Read-only bridge over existing CommonBackendAdapter. No guessed APIs or writes."""
from copy import deepcopy
from agent_runtime import ServiceError
from integration.backend import CommonBackendAdapter

class CommonProjectReader:
    is_mock = True
    writes_enabled = False
    def __init__(self, adapter):
        if type(adapter) is not CommonBackendAdapter or adapter.mode != 'mock':
            raise ValueError('BACKEND_HTTP_NOT_APPROVED')
        self.adapter = adapter
    async def get_project(self, project_id):
        result = await self.adapter.call('B04', project_id=project_id, resource_id=project_id)
        p = result['data']
        if p['project_id'] != project_id or p.get('synthetic') is not True:
            raise ServiceError('PROJECT_FORBIDDEN',403)
        return result
    async def get_project_emails(self, project_id):
        items=[]; cursors=set(); ids=set(); cursor=None
        for _ in range(10):
            params={'limit':100}
            if cursor is not None: params['cursor']=cursor
            result=await self.adapter.call('B06',project_id=project_id,resource_id=project_id,params=params)
            for item in result['data']['items']:
                if item['project_id']!=project_id or item.get('synthetic') is not True:
                    raise ServiceError('PROJECT_FORBIDDEN',403)
                if item['email_id'] in ids: raise ServiceError('CONTEXT_INCOMPLETE',409)
                ids.add(item['email_id']); items.append(deepcopy(item))
                if len(items)>200: raise ServiceError('CONTEXT_INCOMPLETE',409)
            cursor=result['data']['next_cursor']
            if cursor is None:
                return {**result,'data':{'items':items,'next_cursor':None}}
            if not isinstance(cursor,str) or not cursor or cursor in cursors:
                raise ServiceError('CONTEXT_INCOMPLETE',409)
            cursors.add(cursor)
        raise ServiceError('CONTEXT_INCOMPLETE',409)
    async def close(self):
        await self.adapter.client.aclose()
