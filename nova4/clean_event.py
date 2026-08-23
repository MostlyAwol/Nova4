"""Fix and normalize journal data before other systems see it."""


def process(event: dict) -> dict:
    handler = globals().get(event.get("event"))
    if callable(handler) and handler is not process:
        handler(event)
    return event


# Add event-name handlers here as known Frontier fixes are implemented, e.g.:
# def FSDJump(event):
#     ...
