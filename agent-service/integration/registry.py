"""Closed native worker allowlist. No dynamic import names from input."""
from pathlib import Path
from .contracts import IntegrationError

SERVICE_ROOT = Path(__file__).resolve().parents[1]
REGISTRY = {
    'communication': ('06d50d8d7ef5ff0464dcd62c88adb4997654d4c2', 'AgentService.start/execute'),
    'pm': ('f830739abb072372c2f8d428c4f1888434114115', 'PMOrchestrator.handle'),
    'producer': ('ab1cf60418d7a8e83e6bafff1eac08eb437cafce', 'ProducerRuntime.run'),
}
REVIEWED_REGISTRY = {
    'estimator': ('ae3cf3e90de38224a558e9d3e740580c0632c84f', 'Estimator.run'),
    'verification': ('ba48acac88bf853d78a09bce9a9007869e083e73', 'verification.runtime.Runtime.verify'),
}


def resolve(agent, *, scope='chain_a'):
    if scope not in ('chain_a', 'reviewed_fixture'):
        raise IntegrationError('SCOPE_NOT_ALLOWED')
    allowed = {**REGISTRY, **REVIEWED_REGISTRY} if scope == 'reviewed_fixture' else REGISTRY
    if agent not in allowed:
        raise IntegrationError('AGENT_NOT_ALLOWED')
    commit, entry = allowed[agent]
    return {'agent': agent, 'source_commit': commit, 'entry': entry,
            'scope': scope,
            'cwd': str(SERVICE_ROOT), 'import_root': str(SERVICE_ROOT)}
