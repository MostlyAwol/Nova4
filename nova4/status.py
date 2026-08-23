import json
from pathlib import Path
from typing import Callable, Iterable


class StatusReader:
    """Read Status.json as current state, separately from journal events."""

    def __init__(
        self,
        directory: str | Path,
        on_status: Callable[[dict], None],
        on_error: Callable[[str], None] | None = None,
    ):
        self.path = Path(directory) / "Status.json"
        self.on_status = on_status
        self.on_error = on_error or (lambda message: None)
        self._read_pending = False

    def request_initial_read(self):
        self._read_pending = self.path.exists()

    def process_changes(self, changed_paths: Iterable[Path]):
        if any(path.name == "Status.json" for path in changed_paths):
            self._read_pending = True
        if not self._read_pending:
            return

        try:
            status = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            # Watchdog can report a write before it is complete. Leave the read
            # pending so the Tk loop retries without polling for file changes.
            self.on_error(f"Could not read complete Status.json yet: {error}")
            return

        if not isinstance(status, dict):
            self.on_error("Ignored Status.json because it was not a JSON object")
            return

        self._read_pending = False
        self.on_status(status)
