"""Explicit Fixture Replay driver, outside Runtime; NOT a model capability test."""
from copy import deepcopy
import json

from communication_agent import read_json
from model_adapter import ScriptedFake, ModelTurn, ToolCall
from producer_plan_mapper import REFERENCES


def load_case(index):
    return deepcopy(read_json(REFERENCES/'producer-original.json')['scenarios'][index])


def scripted_plan(case):
    """Expected output is used ONLY as a stored fake response, never as context.

    Runtime independently gates missing/safety/schedule/search and may stop before
    consuming these turns. Case ID does not select runtime logic.
    """
    inp=case['input']
    query=str(inp['brief']['purpose']['value'] or '제작 근거 검토')
    turns=[ModelTurn(calls=[ToolCall('fixture-search','search_evidence',dict(query=query,top_k=5))])]
    calls=[]
    for i,snapshot in enumerate(inp['rate_snapshots']):
        for kind in ('crew','equipment'):
            if any(r['kind']==kind for r in snapshot['response']['data']['items']):
                calls.append(ToolCall('fixture-rate-'+str(i)+'-'+kind,'get_rates',dict(kind=kind,as_of=snapshot['as_of'])))
    if calls: turns.append(ModelTurn(calls=calls))
    turns.append(ModelTurn(final=json.dumps(case['expected_output'],ensure_ascii=False)))
    return ScriptedFake(turns)
