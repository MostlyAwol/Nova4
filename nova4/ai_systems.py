"""Final, LLM-only event enrichment stage."""


def process(event: dict) -> dict:
    handler = globals().get(event.get("event"))
    if callable(handler) and handler is not process:
        handler(event)
    return event
