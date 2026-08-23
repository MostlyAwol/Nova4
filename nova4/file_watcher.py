from pathlib import Path
from queue import Empty, SimpleQueue

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer


def _is_elite_file(path: Path) -> bool:
    return path.name == "Status.json" or (
        path.name.startswith("Journal.") and path.name.endswith(".log")
    )


class _EliteFileEventHandler(FileSystemEventHandler):
    def __init__(self, notifications: SimpleQueue[Path]):
        self.notifications = notifications

    def on_created(self, event: FileSystemEvent):
        self._notify(event.src_path, event.is_directory)

    def on_modified(self, event: FileSystemEvent):
        self._notify(event.src_path, event.is_directory)

    def on_moved(self, event: FileSystemEvent):
        self._notify(event.dest_path, event.is_directory)

    def _notify(self, path: str, is_directory: bool):
        changed_path = Path(path)
        if not is_directory and _is_elite_file(changed_path):
            self.notifications.put(changed_path)


class EliteFileWatcher:
    """Watch Elite's journal directory using native filesystem notifications."""

    def __init__(self, directory: str | Path):
        self.directory = Path(directory)
        self._notifications: SimpleQueue[Path] = SimpleQueue()
        self._observer: Observer | None = None

    def start(self):
        if not self.directory.is_dir():
            raise FileNotFoundError(f"Elite directory does not exist: {self.directory}")
        if self._observer is not None:
            return

        self._observer = Observer()
        self._observer.schedule(
            _EliteFileEventHandler(self._notifications),
            str(self.directory),
            recursive=False,
        )
        self._observer.start()

    def get_changes(self) -> set[Path]:
        changed_paths = set()
        while True:
            try:
                changed_paths.add(self._notifications.get_nowait())
            except Empty:
                return changed_paths

    def stop(self):
        if self._observer is None:
            return
        self._observer.stop()
        self._observer.join()
        self._observer = None
