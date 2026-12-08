import tempfile
from pathlib import Path
import unittest
from integration.recovery import FileReservationLedger

class RecoveryTests(unittest.TestCase):
    def test_restart_refuses_reserved_write_and_stores_no_payload(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            ledger = FileReservationLedger(directory)
            key = ('B14', 'PROJ-TEST', None, 'run-1')
            self.assertTrue(ledger.reserve(key, 'a' * 64))
            self.assertFalse(FileReservationLedger(directory).reserve(key, 'a' * 64))
            self.assertFalse(FileReservationLedger(directory).reserve(key, 'b' * 64))
            files = list(Path(directory).iterdir())
            self.assertEqual(len(files), 1)
            self.assertNotIn('PROJ-TEST', files[0].read_text())
    def test_corrupt_record_is_never_treated_as_retry_permission(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            ledger = FileReservationLedger(directory)
            key = ('B08', 'P', None, 'one')
            self.assertTrue(ledger.reserve(key, 'a' * 64))
            next(Path(directory).iterdir()).write_text('partial')
            self.assertFalse(ledger.reserve(key, 'a' * 64))
