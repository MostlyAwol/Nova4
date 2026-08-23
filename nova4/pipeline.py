from copy import deepcopy
from typing import Callable

from nova4 import ai_systems, clean_event, map_systems, mood_system, state_systems
from nova4.database import Database


class EventPipeline:
    """Archive, display, and process journal events in the agreed order."""

    def __init__(
        self,
        database: Database,
        show_raw_event: Callable[[dict, int], None],
        consume_ai_event: Callable[[dict], None] | None = None,
    ):
        self.database = database
        self.show_raw_event = show_raw_event
        self.consume_ai_event = consume_ai_event or (lambda event: None)

    def process(self, raw_event: dict, raw_json: str) -> dict:
        # Persistence happens first, while raw_json is still the exact journal line.
        database_id = self.database.save_raw_event(raw_event, raw_json)

        # The GUI and processing copies cannot be changed through shared references.
        self.show_raw_event(deepcopy(raw_event), database_id)
        event = deepcopy(raw_event)

        event = clean_event.process(event)
        event = state_systems.process(event)
        event = mood_system.process(event)
        event = map_systems.process(event)
        event = ai_systems.process(event)  # AI Systems must always remain last.

        self.consume_ai_event(event)
        return event
