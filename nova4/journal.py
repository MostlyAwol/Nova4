import json
from pathlib import Path
from typing import Callable, Iterable


DEFAULT_JOURNAL_DIRECTORY = (
    Path.home() / "Saved Games" / "Frontier Developments" / "Elite Dangerous"
)


def _is_journal(path: Path) -> bool:
    return path.name.startswith("Journal.") and path.name.endswith(".log")


class JournalReader:
    """Tail complete JSON lines from the active Elite Dangerous journal."""

    def __init__(
        self,
        directory: str | Path,
        on_event: Callable[[dict, str], None],
        on_error: Callable[[str], None] | None = None,
    ):
        self.directory = Path(directory)
        self.on_event = on_event
        self.on_error = on_error or (lambda message: None)
        self._path: Path | None = None
        self._file = None
        self._buffer = ""

    def start(self):
        newest = self._newest_journal()
        if newest is not None:
            self._open(newest, start_at_end=True)

    def catch_up_after_watcher_start(self):
        """Read lines written between the initial open and observer startup."""
        self._read_available()

    def process_changes(self, changed_paths: Iterable[Path]):
        journal_paths = [path for path in changed_paths if _is_journal(path)]
        if not journal_paths:
            return

        active_path = self._path
        if active_path is not None and active_path in journal_paths:
            self._read_available()

        new_journals = [
            path for path in journal_paths if path != active_path and path.exists()
        ]
        if not new_journals:
            return

        newest = max(new_journals, key=self._journal_sort_key)
        if active_path is None or self._journal_sort_key(newest) > self._journal_sort_key(
            active_path
        ):
            self._open(newest, start_at_end=False)
            self._read_available()

    def _newest_journal(self) -> Path | None:
        journals = list(self.directory.glob("Journal.*.log"))
        if not journals:
            return None
        return max(journals, key=self._journal_sort_key)

    @staticmethod
    def _journal_sort_key(path: Path) -> tuple[int, str]:
        try:
            modified = path.stat().st_mtime_ns
        except OSError:
            modified = 0
        return modified, path.name

    def _open(self, path: Path, start_at_end: bool):
        self.close()
        try:
            self._file = path.open("r", encoding="utf-8")
            self._path = path
            self._buffer = ""
            if start_at_end:
                self._file.seek(0, 2)
        except OSError as error:
            self._file = None
            self._path = None
            self.on_error(f"Could not open journal {path}: {error}")

    def _read_available(self):
        if self._file is None:
            return
        try:
            chunk = self._file.read()
        except (OSError, UnicodeError) as error:
            self.on_error(f"Could not read journal {self._path}: {error}")
            return

        if not chunk:
            return

        self._buffer += chunk
        lines = self._buffer.splitlines(keepends=True)
        self._buffer = ""

        for line in lines:
            if not line.endswith(("\n", "\r")):
                self._buffer = line
                continue
            raw_json = line.rstrip("\r\n")
            if not raw_json.strip():
                continue
            try:
                event = json.loads(raw_json)
            except json.JSONDecodeError as error:
                self.on_error(f"Skipped invalid journal JSON: {error}")
                continue
            if not isinstance(event, dict):
                self.on_error("Skipped journal JSON that was not an object")
                continue
            self.on_event(event, raw_json)

    def close(self):
        if self._file is not None:
            self._file.close()
        self._file = None
        self._path = None
        self._buffer = ""
