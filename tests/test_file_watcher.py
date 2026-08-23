import tempfile
import unittest
from pathlib import Path
from queue import SimpleQueue

from watchdog.events import FileCreatedEvent, FileModifiedEvent, FileMovedEvent

from nova4.file_watcher import EliteFileWatcher, _EliteFileEventHandler


class EliteFileWatcherTests(unittest.TestCase):
    def test_handler_forwards_journal_and_status_changes(self):
        notifications = SimpleQueue()
        handler = _EliteFileEventHandler(notifications)

        handler.dispatch(FileCreatedEvent("Journal.01.log"))
        handler.dispatch(FileModifiedEvent("Status.json"))
        handler.dispatch(FileMovedEvent("temporary.tmp", "Journal.02.log"))
        handler.dispatch(FileModifiedEvent("unrelated.txt"))

        self.assertEqual(notifications.get_nowait(), Path("Journal.01.log"))
        self.assertEqual(notifications.get_nowait(), Path("Status.json"))
        self.assertEqual(notifications.get_nowait(), Path("Journal.02.log"))
        self.assertTrue(notifications.empty())

    def test_start_and_stop_watchdog_observer(self):
        with tempfile.TemporaryDirectory() as directory:
            watcher = EliteFileWatcher(directory)
            watcher.start()
            self.assertIsNotNone(watcher._observer)
            self.assertTrue(watcher._observer.is_alive())
            watcher.stop()
            self.assertIsNone(watcher._observer)

    def test_observer_receives_a_real_filesystem_event(self):
        with tempfile.TemporaryDirectory() as directory:
            watcher = EliteFileWatcher(directory)
            watcher.start()
            status_path = Path(directory) / "Status.json"
            status_path.write_text('{"Flags": 1}', encoding="utf-8")

            changed_path = watcher._notifications.get(timeout=2)

            self.assertEqual(changed_path, status_path)
            watcher.stop()
