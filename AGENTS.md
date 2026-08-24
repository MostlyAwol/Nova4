# AGENTS.md

## Purpose

This repository is intended to be worked on with Codex or another coding agent.

The main architecture and behavior are defined in `DESIGN.md`. Read that file before making architectural changes.

## Important Working Rules

1. Keep the code easy for the owner to read and edit manually.
2. Prefer straightforward Python over clever abstractions.
3. Do not combine unrelated responsibilities into one large event handler.
4. Do not split the project into a large number of tiny files unless the current file has actually become hard to manage.
5. Preserve the event-name handler style where practical, for example:

```python
def FSDJump(event):
    ...


def Scan(event):
    ...
```

6. If a module does not care about an event, it should simply skip it.
7. `Status.json` is not a journal event stream. Handle it separately.
8. Runtime state lives in memory. SQLite persists it between runs.
9. Raw journal events must be saved before downstream mutation.
10. The RAW event GUI must show the original event, not a modified version.
11. Clean Event is for fixes and normalization only.
12. State logic belongs in State Systems.
13. Mood logic belongs in Mood Systems.
14. Star-system/body knowledge belongs in Map Systems.
15. AI-specific notes and enrichment belong only in AI Systems.
16. AI Systems is ALWAYS the final event-processing module.
17. Do not let AI enrichment affect application logic.
18. Do not invent unsupported Elite Dangerous event behavior.
19. Do not redesign agreed architecture without explicit approval.
20. When something is unclear, prefer a small implementation that preserves extension points rather than inventing a large framework.

## Development Style

The owner is comfortable editing Python but wants the project to remain approachable.

Prefer:

- clear function names;
- normal dictionaries/lists where they are sufficient;
- small focused helper functions;
- obvious module boundaries;
- comments explaining why unusual Elite Dangerous handling is necessary;
- simple SQLite access through shared database code;
- data-driven lookup tables for name normalization.
- common popular libraries are welcomed when they make it easier to review the code.

Avoid unless clearly needed:

- dependency injection frameworks;
- plugin frameworks;
- deep inheritance trees;
- metaclasses;
- unnecessary decorators;
- excessive dataclass/model layers;
- over-engineered repositories/services for simple SQLite operations;
- premature concurrency;
- premature optimization.

## Initial Implementation Priorities

Build incrementally.

A reasonable first implementation order is:

1. shared database setup;
2. journal watcher/reader;
3. raw-event persistence;
4. raw-event GUI list and double-click viewer;
5. Clean Event dispatch structure;
6. State Systems structure;
7. separate `Status.json` reader feeding State Systems;
8. Map Systems foundation;
9. Mood placeholder/foundation only;
10. AI Systems foundation, always last.

Do not attempt to fully implement every Elite Dangerous event in the first pass.

## Database Guidance

SQLite is the persistent store.

Use shared database functionality rather than opening unrelated connections throughout the program.

Raw journal events should retain the complete original JSON so they can be replayed later.

State data should be simple to save and restore.

Map-related persistent data should support:

- systems;
- bodies;
- parent relationships;
- body-linked information such as rings, signals, stations, settlements, and POIs;
- full cleaned data when useful, including JSON storage where appropriate.

Do not assume `BodyID` is globally unique. Scope body identity to the system, such as `(SystemAddress, BodyID)`.

## Map Systems Guidance

Map Systems is a major feature and should not be reduced to a simple flat list.

The current memory map is lightweight and only represents the current system.

The database stores the detailed persistent knowledge used to reconstruct that memory map and generate the HTML view.

`Scan` is expected to be the primary body/hierarchy event.

Missing parents may appear before their own scan data. Create placeholders keyed by ID and fill them later.

Barycenters remain real hierarchy nodes.

On `FSDJump`, the current memory map is cleared and the incoming system is reconstructed from SQLite when prior knowledge exists.

## AI Systems Guidance

AI Systems enriches the event for an LLM after every other application subsystem has finished.

Typical AI-only additions include:

- explanatory notes;
- lore/context notes;
- readable conversions;
- derived calculations;
- useful current-state context.

Example:

```python
if evt.get("MarketID") == 3708415488:
    evt["Information"] = (
        "NULL MIRIDIAN is our personal Fleet Carrier being captained by "
        "Melisie Mercer. This is a safe harbor in the black."
    )
```

AI fields must not become dependencies of State, Mood, or Map Systems.

## Scope Discipline

If a requested change affects only one subsystem, keep the change in that subsystem when possible.

Before adding a new abstraction, ask:

- Does this make the owner's future edits easier?
- Is this solving a problem that actually exists now?
- Can this be done clearly with a normal function or dictionary instead?

If the simple solution is adequate, use the simple solution.
