import json
import tkinter as tk
from tkinter import ttk


class RawEventWindow:
    """Small debugging GUI for the untouched journal event stream."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self._raw_events: dict[str, dict] = {}

        root.title("Nova4 - RAW Journal Events")
        root.geometry("700x500")

        frame = ttk.Frame(root, padding=8)
        frame.pack(fill=tk.BOTH, expand=True)

        self.event_list = ttk.Treeview(
            frame,
            columns=("event", "timestamp"),
            show="headings",
            selectmode="browse",
        )
        self.event_list.heading("event", text="Event")
        self.event_list.heading("timestamp", text="Journal timestamp")
        self.event_list.column("event", width=240, anchor=tk.W)
        self.event_list.column("timestamp", width=300, anchor=tk.W)
        self.event_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.event_list.bind("<Double-1>", self._open_selected_event)

        scrollbar = ttk.Scrollbar(
            frame, orient=tk.VERTICAL, command=self.event_list.yview
        )
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.event_list.configure(yscrollcommand=scrollbar.set)

    def add_raw_event(self, event: dict, database_id: int):
        item_id = str(database_id)
        self._raw_events[item_id] = event
        self.event_list.insert(
            "",
            tk.END,
            iid=item_id,
            values=(event.get("event", "Unknown"), event.get("timestamp", "")),
        )
        self.event_list.see(item_id)

    def _open_selected_event(self, _mouse_event=None):
        selected = self.event_list.selection()
        if not selected:
            return

        event = self._raw_events[selected[0]]
        viewer = tk.Toplevel(self.root)
        viewer.title(f"RAW Event - {event.get('event', 'Unknown')}")
        viewer.geometry("800x600")

        frame = ttk.Frame(viewer)
        frame.pack(fill=tk.BOTH, expand=True)
        text = tk.Text(frame, wrap=tk.NONE, padx=8, pady=8)
        text.insert("1.0", json.dumps(event, indent=2, ensure_ascii=False))
        text.configure(state=tk.DISABLED)
        vertical = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=text.yview)
        horizontal = ttk.Scrollbar(frame, orient=tk.HORIZONTAL, command=text.xview)
        text.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)

        text.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
