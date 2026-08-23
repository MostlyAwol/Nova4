"""Current-system map and persistent system knowledge foundation."""


def process(event: dict) -> dict:
    handler = globals().get(event.get("event"))
    if callable(handler) and handler is not process:
        handler(event)
    return event


# Expected first handlers are FSDJump(event) and Scan(event). Their detailed
# behavior is deliberately deferred until the map foundation is implemented.
