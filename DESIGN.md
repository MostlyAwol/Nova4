# Nova4 Design

## Purpose

Nova4 is a Python third-party tool for Elite Dangerous. It watches Elite Dangerous journal files and `Status.json`, keeps useful application state in memory, builds a current-system map, persists data to SQLite, provides a raw-event debugging GUI, and prepares enriched event data for an LLM.

This document records the agreed architecture. Details marked as deferred/open should not be invented during initial implementation.

## Core Design Principles

- Keep the code easy to read and edit manually.
- Avoid one giant event handler that performs unrelated work.
- Each major subsystem handles only its own responsibility.
- Journal events use the Elite Dangerous `event` name as the primary handler name where practical.
- Modules do not need handlers for events they do not care about.
- `Status.json` is current-state data and must not be forced through the journal-event pipeline.
- SQLite is persistent storage; runtime state lives in memory.
- AI processing is always last.

## Journal Event Flow

The agreed journal pipeline is:

```text
Journal Event
    ↓
Save RAW event to SQLite
    ↓
Add RAW event to GUI
    ↓
Clean Event module
    ↓
State Systems
    ↓
Mood System
    ↓
Map Systems
    ↓
AI Systems   ← ALWAYS LAST
    ↓
LLM / later AI consumer
```

The exact placement of Mood relative to other non-AI downstream modules may be adjusted later if a real dependency requires it, but AI Systems must remain last.

## Journal Reader

The journal reader watches the active Elite Dangerous journal log and reads new JSON events as they are appended.

Each raw journal event must be preserved before downstream modification.

The raw event is:

1. saved to SQLite for history/reprocessing;
2. copied to the GUI for debugging;
3. passed to the Clean Event module as the working event.

The GUI/raw archive must not be accidentally changed by later mutation of the working event.

## RAW Event GUI

The GUI is primarily a debugging and development tool at this stage.

For every journal event:

- add one row/item showing the event name;
- retain the complete raw event for that row;
- double-clicking the event opens a window showing the complete event in an easy-to-read pretty-printed format.

The GUI must show what Elite Dangerous actually emitted, before cleaning or enrichment.

## Event Handler Style

Where practical, modules should dispatch using the journal event name directly.

Example concept:

```python
def FSDJump(event):
    ...


def Scan(event):
    ...
```

A module should simply skip an event if it has no handler for that event.

Avoid large `if/elif` chains when simple name-based dispatch will remain clearer.

## Clean Event Module

The Clean Event module prepares Elite Dangerous event data for every downstream subsystem.

Responsibilities:

- fix known Frontier event bugs;
- fix known typos/inconsistencies;
- normalize internal game identifiers into useful game-facing names;
- normalize values into consistent formats;
- leave unrelated event data alone.

Example: translate Frontier's internal ship type identifier into the normal ship name shown in Elite Dangerous.

Normalization mappings should be easy to find and edit. Do not bury large mapping tables inside unrelated event logic.

### Boundary

Clean Event makes Elite's data consistent. It should not contain gameplay decisions, state logic, map logic, mood logic, or LLM-specific commentary.

## SQLite / Database Service

All modules that require persistence should use shared database functionality rather than opening unrelated SQLite connections everywhere.

SQLite is used for:

- raw journal event history;
- state persistence between runs;
- detailed star-system/body/map knowledge;
- related map data such as signals, stations, and settlements.

Database schema details should be implemented in a way that stays straightforward to modify.

## State Systems

Use one state systems module initially rather than creating a separate Python file for every state.

Current factual state groups are:

- Ship
- Flight
- Nova
- Mission

System/star-system state belongs to Map Systems instead.

Mood is separate from the general factual state module.

### Runtime and persistence

States live in memory during runtime.

A state may be represented as a list of dictionaries or another similarly simple Python structure.

Each state is saved separately to SQLite as JSON (or an equivalent simple representation).

When a state changes:

1. update the in-memory state;
2. immediately persist that changed state to SQLite.

On startup, persisted states are loaded from SQLite back into memory.

The database is not the working copy of state during normal runtime.

## Status.json

`Status.json` is handled separately from journal events.

It is current-state data, not an event stream.

The Status reader feeds State Systems directly. State Systems may combine journal events and `Status.json` information when maintaining Ship, Flight, Nova, or Mission state.

Do not create fake journal events merely to force Status data through the journal pipeline.

Other modules should normally consume the resulting state rather than parsing `Status.json` themselves.

## Mood System

Mood will be a separate module.

The detailed mood design is intentionally deferred until the rest of the application is working.

Current planned behavior:

- journal events can affect mood values;
- the effect may depend on the event type;
- the effect may also depend on other event data and current state/context;
- many events may have no mood effect;
- mood lives in memory and is persisted to SQLite after it changes.

Do not invent the mood model, mood variables, formulas, or scoring system yet.

## Map Systems

Map Systems is a major subsystem and should be designed carefully.

### Current-system memory map

Only the current star system needs to be represented as an active memory map.

The memory map is deliberately lightweight. It is a structural representation used by the running application.

For mapped bodies/nodes it should retain the information needed for hierarchy and quick understanding, including:

- object/body ID;
- parent ID where applicable;
- name when known;
- object type;
- distance from the main/arrival star;
- ring presence and ring type;
- station type where applicable;
- settlement presence/type where applicable;
- biological/geological signals and other POIs where applicable;
- children/hierarchy information as needed by the implementation.

Detailed physical/orbital values such as surface temperature or rotation period do not need to be duplicated into the lightweight memory map merely for runtime convenience.

### Hierarchy

The map should represent the actual parent-child hierarchy.

Expected visual structure is conceptually:

```text
Main Star
├── Planet
│   ├── Moon
│   ├── Ring
│   ├── Biological Signals
│   └── Settlement
├── Barycenter
│   ├── Body
│   └── Body
└── Secondary Star
    └── Planet
```

Bodies should be ordered consistently using their distance from the main/arrival star while preserving their parent-child grouping.

### Body IDs and missing parents

Elite events provide IDs for map-relevant bodies and parent IDs/parent hierarchy when available.

The body ID is the stable key for an entry within a system.

If an event references a parent that has not yet been seen:

- create a placeholder for that parent ID;
- attach the child to it;
- fill the placeholder when the parent's event arrives later.

This allows the map to be built incrementally in whatever order events arrive.

### Barycenters

Barycenters are first-class hierarchy nodes even though they contain little descriptive information.

They remain in the memory hierarchy and appear as a visible row in the HTML map identifying the row as a barycenter.

Do not invent fake physical information for barycenters.

### Scan event

`Scan` is expected to be the main authoritative source for body records and hierarchy information.

It provides most of the physical/orbital body data plus the body ID and parent relationship used to build the system structure.

When a `Scan` event arrives, Map Systems should create or update the relevant body record and hierarchy information.

### Additional body-linked information

If useful information can be tied to a system/body ID, save it.

Examples include:

- biological signals;
- geological signals;
- rings;
- stations;
- settlements;
- POIs;
- other future discoveries associated with a body.

Related information should normally use its own database table/record type and reference the body using the system plus body ID, rather than forcing every type of information into the main body row.

Use `(SystemAddress, BodyID)` or an equivalent system-scoped identifier rather than assuming BodyID is globally unique.

The full cleaned data associated with a record may be stored as JSON where that keeps the schema simpler and preserves useful information.

### Persistent system knowledge

SQLite should store as much useful normalized system/body information as possible.

The database is the authoritative persistent knowledge store for previously discovered systems.

The current memory map is generated/reconstructed from this stored information rather than needing to be saved as one giant serialized map object.

### FSDJump behavior

`FSDJump` changes the current system.

On entering a new system:

1. finish/persist any pending current-system information;
2. clear the current memory map;
3. identify the incoming system using `SystemAddress` and retain its name for display;
4. query SQLite for previously stored information for that system;
5. if found, reconstruct the memory map from the stored records;
6. otherwise begin a new empty/current system map;
7. continue updating it as new events arrive.

This is required because already-discovered bodies may not be scannable again on a later visit.

### HTML system map

Map Systems will automatically create an HTML representation of the current system.

The HTML version is different from the lightweight memory map:

- it should display the hierarchy in a readable form;
- barycenters appear as visible rows;
- it may display all useful information stored in the database;
- detailed physical/orbital values belong here even when they are not kept in the lightweight memory map;
- it should be regenerated/updated as new map information arrives.

The exact HTML visual design is deferred.

## AI Systems

AI Systems is always the final event-processing module.

Its purpose is to make the cleaned/processed event easier for an LLM to understand.

It may:

- add explanatory notes;
- add contextual information;
- perform useful calculations/conversions;
- add human-readable forms of awkward game values;
- use current state, mood, map information, and database lookups when helpful;
- add application/lore-specific knowledge for the LLM.

Example concept:

```python
if evt.get("MarketID") == 3708415488:
    evt["Information"] = (
        "NULL MIRIDIAN is our personal Fleet Carrier being captained by "
        "Melisie Mercer. This is a safe harbor in the black."
    )
```

### Boundary

AI Systems annotations are intended for LLM understanding, not application logic.

Because AI Systems is last, AI-specific fields must not affect State Systems, Mood, or Map Systems.

## Raw Event Replay

Raw events are saved specifically so they can be reprocessed later if normalization, state, map, or AI logic changes.

A future replay/testing mechanism should be possible without redesigning the architecture, but the exact replay interface is not yet specified.

## Deferred / Open Decisions

Do not make major architecture decisions for these without a concrete implementation need or explicit instruction:

- GUI framework/toolkit;
- exact SQLite schema and migrations;
- exact mood variables/formulas;
- final HTML layout/style;
- exact module/file names;
- detailed replay UI/CLI;
- LLM API/provider integration;
- exact event coverage for each subsystem.

The initial implementation should establish the clean pipeline and extensible handler structure without prematurely implementing every possible Elite Dangerous event.
