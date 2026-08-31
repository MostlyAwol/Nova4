import argparse
import tkinter as tk
from pathlib import Path

from nova4 import state_systems
from nova4.database import Database
from nova4.file_watcher import EliteFileWatcher
from nova4.gui import RawEventWindow
from nova4.journal import DEFAULT_JOURNAL_DIRECTORY, JournalReader
from nova4.pipeline import EventPipeline
from nova4.status import StatusReader


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Nova4 Elite Dangerous companion")
    parser.add_argument(
        "--journal-dir",
        type=Path,
        default=DEFAULT_JOURNAL_DIRECTORY,
        help="Elite Dangerous journal directory",
    )
    parser.add_argument(
        "--database",
        type=Path,
        default=Path("data") / "nova4.sqlite3",
        help="SQLite database path",
    )
    return parser


def run(journal_directory: Path, database_path: Path):
    database = Database(database_path)
    state_systems.initialize(database)
    root = tk.Tk()
    gui = RawEventWindow(root)
    pipeline = EventPipeline(database, gui.add_raw_event)

    def report_journal_error(message: str):
        print(message)

    journal = JournalReader(journal_directory, pipeline.process, report_journal_error)
    journal.start()
    status = StatusReader(
        journal_directory, state_systems.process_status, report_journal_error
    )
    file_watcher = EliteFileWatcher(journal_directory)
    file_watcher.start()
    journal.catch_up_after_watcher_start()
    status.request_initial_read()

    def process_file_notifications():
        changed_paths = file_watcher.get_changes()
        journal.process_changes(changed_paths)
        status.process_changes(changed_paths)
        root.after(50, process_file_notifications)

    def close():
        file_watcher.stop()
        journal.close()
        database.close()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", close)
    root.after(0, process_file_notifications)
    root.mainloop()


def main():
    args = build_parser().parse_args()
    run(args.journal_dir, args.database)
