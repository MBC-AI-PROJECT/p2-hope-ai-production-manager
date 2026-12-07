"""Offline 실행의 네트워크 시도를 계측하고 전송 전에 차단한다."""
import contextvars
import sys

_active=contextvars.ContextVar('negotiator_offline_meter',default=None)


def _audit(event,args):
    meter=_active.get()
    if meter is not None and event in ('socket.connect','socket.getaddrinfo','socket.bind','socket.sendto'):
        meter.counts['network_attempts']+=1
        raise PermissionError('Offline 실행에서는 네트워크를 사용할 수 없습니다.')


sys.addaudithook(_audit)


class OfflineMeter:
    def __init__(self):
        self.counts={kind+'_'+suffix:0 for kind in ('network','backend','agent','llm') for suffix in ('attempts','successes')}

    def __enter__(self):
        self.token=_active.set(self); return self

    def __exit__(self,*args): _active.reset(self.token)

    def external(self,kind):
        if kind not in ('backend','agent','llm'): raise ValueError('지원하지 않는 호출 종류')
        self.counts[kind+'_attempts']+=1
        raise PermissionError('실제 외부 서비스 호출은 지원하지 않습니다.')


def current_counts():
    meter=_active.get()
    return dict(meter.counts) if meter else None
