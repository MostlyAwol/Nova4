import tempfile
import unittest
from pathlib import Path

from nova4.database import Database


class DatabaseTests(unittest.TestCase):
    def test_raw_event_is_stored_verbatim(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Database(Path(directory) / "nova4.sqlite3")
            raw_json = '{ "timestamp":"3309-01-01T00:00:00Z", "event":"Scan" }'
            event = {"timestamp": "3309-01-01T00:00:00Z", "event": "Scan"}

            row_id = database.save_raw_event(event, raw_json)
            row = database.connection.execute(
                "SELECT * FROM raw_journal_events WHERE id = ?", (row_id,)
            ).fetchone()

            self.assertEqual(row["event_name"], "Scan")
            self.assertEqual(row["raw_json"], raw_json)
            database.close()

    def test_state_data_round_trips_as_json(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Database(Path(directory) / "nova4.sqlite3")

            database.save_state("ship", {"fuel_tons": 12.5})

            self.assertEqual(database.load_state("ship"), {"fuel_tons": 12.5})
            database.close()
