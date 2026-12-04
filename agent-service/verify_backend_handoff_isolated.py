"""Run the UNMODIFIED official Backend handoff test in its own temporary cluster.

Invoke with Backend Python/pytest and P2_BACKEND_WORKTREE + P2_TEST_PG_BIN.
No existing database credentials or service connections are used.
"""
import os
from pathlib import Path
import sys

import pytest

BACKEND = Path(os.environ['P2_BACKEND_WORKTREE']).resolve()
sys.path[:0] = [str(BACKEND), str(BACKEND/'tests')]
from test_prepare_test import isolated_test_engine
from test_be03_write_api import credentials, database
from test_agent_http_handoff import test_loopback_communication_agent_handoff


@pytest.fixture(autouse=True)
def use_owned_cluster(isolated_test_engine, monkeypatch):
    import test_be03_write_api
    monkeypatch.setenv('P2_RUN_DB_TESTS','1')
    # The official fixture checks presence; actual credentials stay in its owned engine.
    monkeypatch.setenv('P2_DB_PASSWORD','isolated-engine-placeholder-not-a-credential')
    monkeypatch.setattr(test_be03_write_api,'engine_for',lambda *args,**kwargs:isolated_test_engine)
