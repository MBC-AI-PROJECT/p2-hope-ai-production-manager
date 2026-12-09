"""Explicit local preparation only. Never constructs a paid provider client."""
import argparse
from dataclasses import dataclass, field
from importlib.metadata import PackageNotFoundError, version
import json
import os
from pathlib import Path

from model_adapter import FakeInquiryModel, ScriptedFake

LOCAL_FILE = Path(__file__).resolve().parents[2] / '.env.openai.local'
MODES = ('deterministic_fake', 'fixture_replay', 'openai_live')

class PreparationError(ValueError):
    pass

@dataclass(frozen=True)
class LocalSettings:
    mode: str = 'deterministic_fake'
    api_key: str = field(default='', repr=False)

    def __post_init__(self):
        if self.mode not in MODES:
            raise PreparationError('INVALID_MODEL_MODE')


def load_settings(*, local_file=None, environ=None):
    """Opt-in file read; allowlist only, no dotenv evaluation, no environment mutation.

    Explicit process environment values take precedence, including empty values.
    Nothing in the existing PM runtime automatically calls this function.
    """
    values = {}
    allowed = {'OPENAI_API_KEY', 'P2_PM_MODEL_MODE'}
    if local_file is not None:
        try:
            lines = Path(local_file).read_text(encoding='utf-8-sig').splitlines()
        except (OSError, UnicodeError):
            raise PreparationError('LOCAL_SETTINGS_UNREADABLE') from None
        for line in lines:
            if not line.strip() or line.lstrip().startswith('#'):
                continue
            name, sep, value = line.partition('=')
            name = name.strip()
            if not sep or name not in allowed or name in values:
                raise PreparationError('INVALID_LOCAL_SETTINGS')
            # Literal single-line values only. No expansion, evaluation or arbitrary exports.
            values[name] = value.strip()
    source = os.environ if environ is None else environ
    values.update({name: source[name] for name in allowed if name in source})
    return LocalSettings(mode=values.get('P2_PM_MODEL_MODE', 'deterministic_fake'),
                         api_key=values.get('OPENAI_API_KEY', '').strip())


def preflight(settings):
    try:
        sdk = version('openai')
    except PackageNotFoundError:
        sdk = None
    return {'mode': settings.mode, 'key_configured': bool(settings.api_key),
        'openai_sdk_version': sdk, 'paid_calls_enabled': False,
        'provider_requests': 0, 'pm_runtime_mode': 'deterministic_fake',
        'live_blockers': ['EXPLICIT_HUMAN_APPROVAL_REQUIRED', 'LIVE_PROVIDER_VALIDATION_NOT_TESTED'] +
                         ([] if sdk else ['OPENAI_SDK_NOT_INSTALLED']) +
                         ([] if settings.api_key else ['KEY_NOT_CONFIGURED'])}


def offline_model(settings, *, fixture_turns=None):
    if settings.mode == 'deterministic_fake':
        return FakeInquiryModel()
    if settings.mode == 'fixture_replay':
        if fixture_turns is None:
            raise PreparationError('FIXTURE_REQUIRED')
        return ScriptedFake(fixture_turns)
    # Even a configured key / environment flag cannot authorize a paid request.
    raise PreparationError('LIVE_NOT_APPROVED')


def main():
    parser = argparse.ArgumentParser(description='No-call local OpenAI preparation check')
    parser.add_argument('--local', action='store_true', help='Explicitly read the ignored local key file')
    args = parser.parse_args()
    try:
        print(json.dumps(preflight(load_settings(local_file=LOCAL_FILE if args.local else None))))
    except PreparationError as exc:
        print(json.dumps({'error': str(exc), 'provider_requests': 0}))
        return 1
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
