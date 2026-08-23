import json
import tempfile
import unittest
from pathlib import Path

from nova4.journal import JournalReader


class JournalReaderTests(unittest.TestCase):
    def test_existing_file_starts_at_end_and_waits_for_complete_lines(self):
        with tempfile.TemporaryDirectory() as directory:
            journal_path = Path(directory) / "Journal.01.log"
            journal_path.write_text('{"event":"Old"}\n', encoding="utf-8")
            received = []
            reader = JournalReader(
                directory, lambda event, raw: received.append((event, raw))
            )
            reader.start()

            with journal_path.open("a", encoding="utf-8") as journal:
                journal.write('{"event":"Part')
                journal.flush()
                reader.process_changes({journal_path})
                self.assertEqual(received, [])

                journal.write('ial"}\n')
                journal.flush()
                reader.process_changes({journal_path})

            self.assertEqual(received[0][0], {"event": "Partial"})
            self.assertEqual(received[0][1], '{"event":"Partial"}')
            reader.close()

    def test_new_journal_is_read_from_the_start(self):
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "Journal.01.log"
            first.write_text("", encoding="utf-8")
            received = []
            reader = JournalReader(directory, lambda event, raw: received.append(event))
            reader.start()

            second = Path(directory) / "Journal.02.log"
            second.write_text(json.dumps({"event": "Fileheader"}) + "\n", encoding="utf-8")
            reader.process_changes({second})

            self.assertEqual(received, [{"event": "Fileheader"}])
            reader.close()
