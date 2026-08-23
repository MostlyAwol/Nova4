import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from nova4.database import Database
from nova4.pipeline import EventPipeline


class PipelineTests(unittest.TestCase):
    def test_raw_copy_is_unchanged_and_ai_runs_last(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Database(Path(directory) / "nova4.sqlite3")
            shown = []
            consumed = []
            calls = []

            def stage(name):
                def process(event):
                    calls.append(name)
                    event[name] = True
                    return event
                return process

            with (
                patch("nova4.pipeline.clean_event.process", stage("clean")),
                patch("nova4.pipeline.state_systems.process", stage("state")),
                patch("nova4.pipeline.mood_system.process", stage("mood")),
                patch("nova4.pipeline.map_systems.process", stage("map")),
                patch("nova4.pipeline.ai_systems.process", stage("ai")),
            ):
                pipeline = EventPipeline(
                    database,
                    lambda event, row_id: shown.append(event),
                    consumed.append,
                )
                result = pipeline.process({"event": "Scan"}, '{"event":"Scan"}')

            self.assertEqual(calls, ["clean", "state", "mood", "map", "ai"])
            self.assertEqual(shown, [{"event": "Scan"}])
            self.assertTrue(result["ai"])
            self.assertTrue(consumed[0]["ai"])
            database.close()


if __name__ == "__main__":
    unittest.main()
