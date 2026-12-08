"""Reproducible offline chain. Prints synthetic evidence, never starts a server."""
import argparse
import asyncio
import json
from .host import IntegrationHost, fixture_input


async def run(scenario, chain='preview', option=None, workspace=False):
    if chain == 'reviewed':
        from .sprint_host import SprintHost
        from .extended_native import build_synthetic_context
        async with SprintHost() as host:
            result = await host.run_offline(fixture_input(1 if scenario == 'normal' else 2),
                key='demo-reviewed-' + option, reviewed=build_synthetic_context(option))
    else:
        async with IntegrationHost() as host:
            result = await host.run(fixture_input(1 if scenario == 'normal' else 2), key='demo-' + scenario)
    expected = 'HUMAN_APPROVAL_REQUIRED' if chain == 'reviewed' and scenario == 'normal' else 'REVIEW_REQUIRED' if scenario == 'normal' else 'BLOCKED'
    state = result['state']
    if workspace:
        from .frontend import workspace_view
        result = workspace_view(result)
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0 if state == expected else 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scenario', choices=('normal', 'missing'), default='normal')
    parser.add_argument('--chain', choices=('preview', 'reviewed'), default='preview')
    parser.add_argument('--option', choices=('A', 'B'))
    parser.add_argument('--workspace', action='store_true', help='Print display-only structured Frontend projection')
    args = parser.parse_args()
    if args.chain == 'reviewed' and args.option is None:
        parser.error('--chain reviewed requires an explicit --option A or B; no automatic selection')
    raise SystemExit(asyncio.run(run(args.scenario, args.chain, args.option, args.workspace)))
