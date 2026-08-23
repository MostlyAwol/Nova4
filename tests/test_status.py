import tempfile
import unittest
from pathlib import Path

from nova4.status import StatusReader


class StatusReaderTests(unittest.TestCase):
    def test_status_goes_to_separate_callback(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "Status.json"
            path.write_text('{"Flags": 1}', encoding="utf-8")
            received = []
            reader = StatusReader(directory, received.append)

            reader.process_changes({path})

            self.assertEqual(received, [{"Flags": 1}])

    def test_incomplete_status_remains_pending_for_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "Status.json"
            path.write_text('{"Flags":', encoding="utf-8")
            received = []
            reader = StatusReader(directory, received.append)

            reader.process_changes({path})
            path.write_text('{"Flags": 2}', encoding="utf-8")
            reader.process_changes(set())

            self.assertEqual(received, [{"Flags": 2}])
