"""Maintain factual Ship, Flight, Nova, and Mission state."""


def process(event: dict) -> dict:
    handler = globals().get(event.get("event"))
    if callable(handler) and handler is not process:
        handler(event)
    return event


def process_status(status: dict) -> dict:
    """Separate entry point for Status.json current-state data."""
    return status


# Journal event handlers and detailed Status.json state updates will live here.
