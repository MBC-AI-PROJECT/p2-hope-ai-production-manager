import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from pm_commands.llm_preparation import (LocalSettings, load_settings, preflight, offline_model, PreparationError)
from model_adapter import FakeInquiryModel, ScriptedFake

class LLMPreparationTests(unittest.TestCase):
    def test_default_never_reads_local_key(self):
        with patch.object(Path, 'read_text', side_effect=AssertionError('unexpected file read')):
            settings = load_settings(environ={})
        self.assertIsInstance(offline_model(settings), FakeInquiryModel)
    def test_key_redacted_and_live_denied(self):
        settings = LocalSettings('openai_live', 'SYNTHETIC_SECRET_SENTINEL')
        self.assertNotIn('SYNTHETIC_SECRET_SENTINEL', repr(settings))
        self.assertNotIn('SYNTHETIC_SECRET_SENTINEL', json.dumps(preflight(settings)))
        with self.assertRaisesRegex(PreparationError, 'LIVE_NOT_APPROVED'):
            offline_model(settings)
    def test_explicit_file_and_environment_precedence(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / '.env.openai.local'
            path.write_text('OPENAI_API_KEY=synthetic-file-value\nP2_PM_MODEL_MODE=fixture_replay\n')
            settings = load_settings(local_file=path, environ={'OPENAI_API_KEY': ''})
            self.assertFalse(preflight(settings)['key_configured'])
            self.assertIsInstance(offline_model(settings, fixture_turns=[]), ScriptedFake)
    def test_malformed_file_does_not_echo_secret(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / '.env.openai.local'
            path.write_text('UNEXPECTED=SYNTHETIC_SECRET_SENTINEL')
            with self.assertRaisesRegex(PreparationError, '^INVALID_LOCAL_SETTINGS$'):
                load_settings(local_file=path, environ={})
    def test_no_silent_mode_fallback(self):
        with self.assertRaisesRegex(PreparationError, 'INVALID_MODEL_MODE'):
            LocalSettings('anything')
        with self.assertRaisesRegex(PreparationError, 'FIXTURE_REQUIRED'):
            offline_model(LocalSettings('fixture_replay'))
