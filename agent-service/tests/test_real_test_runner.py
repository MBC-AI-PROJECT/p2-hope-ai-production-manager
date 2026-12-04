"""No credentials or subprocess execution: runner preflight failure boundaries."""
import subprocess
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from run_real_test_backend import checked, generate_local_tokens, official_python_chain, start_with_local_tokens, token_pair, verify_checkout


class RealTestRunnerTests(unittest.TestCase):
    def test_failed_subprocess_does_not_expose_output(self):
        completed = subprocess.CompletedProcess([],1,'PRIVATE_PASSWORD','PRIVATE_TOKEN')
        with patch('run_real_test_backend.subprocess.run',return_value=completed):
            with self.assertRaises(RuntimeError) as caught:
                checked(['unused'],cwd=Path('.'))
        self.assertEqual(str(caught.exception),'LOCAL_CHECK_FAILED')

    def test_generated_tokens_use_distinct_credentials(self):
        read, write = generate_local_tokens()
        self.assertGreaterEqual(min(len(read), len(write)), 32)
        self.assertNotEqual(read, write)
        self.assertNotEqual((read, write), generate_local_tokens())

    def test_private_input_uses_stdin_only(self):
        from io import BytesIO
        from unittest.mock import MagicMock

        class CapturedPipe(BytesIO):
            def close(self):
                self.packet = self.getvalue()
                super().close()

        pipe = CapturedPipe()
        child = MagicMock(stdin=pipe)
        password = 'sample with spaces and "\\u2603"'
        tokens = generate_local_tokens()
        with patch('run_real_test_backend.subprocess.Popen', return_value=child) as spawn:
            self.assertIs(start_with_local_tokens(Path('.'), password, tokens), child)
        self.assertTrue(pipe.closed)
        self.assertEqual(json.loads(pipe.packet), dict(password=password, read=tokens[0], write=tokens[1]))
        self.assertEqual(spawn.call_args.kwargs['stdin'], subprocess.PIPE)
        self.assertNotIn('env', spawn.call_args.kwargs)
        for value in (password, *tokens):
            self.assertNotIn(value, str(spawn.call_args.args))

    def test_windows_server_requires_the_exact_venv_or_its_direct_redirector(self):
        venv = r'C:\수업 폴더\.venv\Scripts\python.exe'
        base = r'C:\Python312\python.exe'
        args = ' -B -m uvicorn backend.main:app --host 127.0.0.1 --port 8000'
        def observed(image):
            return {'server_path': image, 'command_line': '"' + image + '"' + args}

        self.assertTrue(official_python_chain(observed(venv), venv, base))
        child = observed(base)
        parent = {'image': venv, 'command': observed(venv)['command_line']}
        self.assertTrue(official_python_chain(dict(child, python_parent=parent), venv, base))
        self.assertFalse(official_python_chain(child, venv, base))
        self.assertFalse(official_python_chain(dict(observed(r'C:\other\python.exe'), python_parent=parent), venv, base))
        for field, value in [('image', base), ('command', parent['command'] + ' --reload'),
                             ('command', parent['command'].replace('8000', '8001'))]:
            changed = dict(parent, **{field: value})
            self.assertFalse(official_python_chain(dict(child, python_parent=changed), venv, base))

    def test_wrong_head_refused(self):
        with patch('run_real_test_backend.checked',return_value='other-head'):
            with self.assertRaises(RuntimeError):
                verify_checkout(Path('.'))

    def test_short_or_duplicate_tokens_refused(self):
        for values in [('short','w'*32),('r'*32,'r'*32)]:
            with self.subTest(lengths=list(map(len,values))):
                with patch('run_real_test_backend.hidden',side_effect=values):
                    with self.assertRaises(RuntimeError):
                        token_pair()
