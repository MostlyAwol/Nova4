"""Maintain factual Ship, Flight, CMDR, Mission, and Nova state."""

from copy import deepcopy

from nova4.database import Database


STATE_DEFAULTS = {
    "ship": {
        "ship_type": None,
        "ship_id": None,
        "ship_name": None,
        "ship_ident": None,
        "night_vision": None,
        "landing_gear_down": None,
        "lights_on": None,
        "silent_running": None,
        "hardpoints_deployed": None,
        "hud_mode": None,
        "shields_up": None,
        "flight_assist_on": None,
        "system_pips": None,
        "engine_pips": None,
        "weapon_pips": None,
        "cargo_tons": None,
        "cargo_capacity_tons": None,
        "fuel_tons": None,
        "fuel_capacity_tons": None,
        "in_wing": None,
        "fuel_scooping": None,
        "mass_locked": None,
        "cargo_scoop_deployed": None,
        "fsd_charging": None,
        "fsd_cooldown": None,
        "overheating": None,
        "interdicted": None,
        "legal_state": None,
    },
    "flight": {
        "flight_mode": None,
        "danger_level": None,
        "current_mission_context": None,
        "fsd_jumps_since_docked": 0,
        "ly_traveled_since_docked": 0.0,
    },
    "cmdr": {
        "name": None,
        "vehicle_location": None,
        "credits": None,
    },
    "mission": {},
    "nova": {
        "task_mode": "idle",
        "processing_load": None,
        "sass_level": 1.0,
        "energy_level": 1.0,
    },
}


# Status.json Flags. Named values keep Frontier's bitfield readable.
DOCKED = 1
LANDED = 2
LANDING_GEAR_DOWN = 4
SHIELDS_UP = 8
SUPERCRUISE = 16
FLIGHT_ASSIST_OFF = 32
HARDPOINTS_DEPLOYED = 64
IN_WING = 128
LIGHTS_ON = 256
CARGO_SCOOP_DEPLOYED = 512
SILENT_RUNNING = 1024
SCOOPING_FUEL = 2048
FSD_MASS_LOCKED = 65536
FSD_CHARGING = 131072
FSD_COOLDOWN = 262144
OVERHEATING = 1048576
IN_DANGER = 4194304
BEING_INTERDICTED = 8388608
IN_MAIN_SHIP = 16777216
IN_FIGHTER = 33554432
IN_SRV = 67108864
HUD_ANALYSIS_MODE = 134217728
NIGHT_VISION = 268435456
FSD_JUMP = 1073741824

ON_FOOT = 1
IN_MULTICREW = 4
TELEPRESENCE_MULTICREW = 131072
PHYSICAL_MULTICREW = 262144


_database: Database | None = None
_states = deepcopy(STATE_DEFAULTS)


def initialize(database: Database):
    """Load every independently persisted state into runtime memory."""
    global _database, _states
    _database = database
    _states = deepcopy(STATE_DEFAULTS)

    for state_name, default in STATE_DEFAULTS.items():
        saved = database.load_state(state_name)
        if not isinstance(saved, dict):
            continue
        if default:
            _states[state_name].update(saved)
        else:
            _states[state_name] = saved


def get_state(state_name: str) -> dict:
    """Return a copy so callers cannot bypass change persistence."""
    if state_name not in _states:
        raise KeyError(f"Unknown state: {state_name}")
    return deepcopy(_states[state_name])


def get_all_states() -> dict:
    return deepcopy(_states)


def process(event: dict) -> dict:
    handler = globals().get(event.get("event"))
    if callable(handler) and handler is not process:
        handler(event)
    return event


def process_status(status: dict) -> dict:
    """Update state from Status.json without making it a journal event."""
    ship_changes = {}
    flight_changes = {}
    cmdr_changes = {}

    flags = status.get("Flags")
    if isinstance(flags, int):
        ship_changes.update(
            {
                "night_vision": _flag(flags, NIGHT_VISION),
                "landing_gear_down": _flag(flags, LANDING_GEAR_DOWN),
                "lights_on": _flag(flags, LIGHTS_ON),
                "silent_running": _flag(flags, SILENT_RUNNING),
                "hardpoints_deployed": _flag(flags, HARDPOINTS_DEPLOYED),
                "hud_mode": (
                    "Analysis" if _flag(flags, HUD_ANALYSIS_MODE) else "Combat"
                ),
                "shields_up": _flag(flags, SHIELDS_UP),
                "flight_assist_on": not _flag(flags, FLIGHT_ASSIST_OFF),
                "in_wing": _flag(flags, IN_WING),
                "fuel_scooping": _flag(flags, SCOOPING_FUEL),
                "mass_locked": _flag(flags, FSD_MASS_LOCKED),
                "cargo_scoop_deployed": _flag(flags, CARGO_SCOOP_DEPLOYED),
                "fsd_charging": _flag(flags, FSD_CHARGING),
                "fsd_cooldown": _flag(flags, FSD_COOLDOWN),
                "overheating": _flag(flags, OVERHEATING),
                "interdicted": _flag(flags, BEING_INTERDICTED),
            }
        )
        flight_changes["flight_mode"] = _flight_mode_from_flags(flags)
        flight_changes["danger_level"] = 1.0 if _flag(flags, IN_DANGER) else 0.0

    pips = status.get("Pips")
    if isinstance(pips, list) and len(pips) >= 3:
        # Frontier reports SYS, ENG, WEP in half-pips.
        ship_changes.update(
            {
                "system_pips": pips[0] / 2,
                "engine_pips": pips[1] / 2,
                "weapon_pips": pips[2] / 2,
            }
        )

    fuel = status.get("Fuel")
    if isinstance(fuel, dict):
        main = fuel.get("FuelMain", 0)
        reserve = fuel.get("FuelReservoir", 0)
        if isinstance(main, (int, float)) and isinstance(reserve, (int, float)):
            ship_changes["fuel_tons"] = main + reserve

    if isinstance(status.get("Cargo"), (int, float)):
        ship_changes["cargo_tons"] = status["Cargo"]
    if "LegalState" in status:
        ship_changes["legal_state"] = status["LegalState"]
    if isinstance(status.get("Balance"), (int, float)):
        cmdr_changes["credits"] = status["Balance"]

    flags2 = status.get("Flags2", 0)
    if isinstance(flags, int) and isinstance(flags2, int):
        vehicle_location = _vehicle_location_from_flags(flags, flags2)
        if vehicle_location is not None:
            cmdr_changes["vehicle_location"] = vehicle_location

    _update_state("ship", ship_changes)
    _update_state("flight", flight_changes)
    _update_state("cmdr", cmdr_changes)
    return status


def Commander(event: dict):
    _update_state("cmdr", {"name": event.get("Name")})


def NewCommander(event: dict):
    _update_state("cmdr", {"name": event.get("Name")})


def LoadGame(event: dict):
    _update_state(
        "cmdr",
        {"name": event.get("Commander"), "credits": event.get("Credits")},
    )
    _update_state(
        "ship",
        {
            "ship_type": event.get("Ship"),
            "ship_id": event.get("ShipID"),
            "ship_name": event.get("ShipName"),
            "ship_ident": event.get("ShipIdent"),
            "fuel_tons": event.get("FuelLevel"),
            "fuel_capacity_tons": event.get("FuelCapacity"),
        },
    )


def Loadout(event: dict):
    changes = _present_values(
        {
            "ship_type": event.get("Ship"),
            "ship_id": event.get("ShipID"),
            "ship_name": event.get("ShipName"),
            "ship_ident": event.get("ShipIdent"),
            "cargo_capacity_tons": event.get("CargoCapacity"),
        }
    )
    fuel_capacity = event.get("FuelCapacity")
    if isinstance(fuel_capacity, dict):
        main = fuel_capacity.get("Main", 0)
        reserve = fuel_capacity.get("Reserve", 0)
        if isinstance(main, (int, float)) and isinstance(reserve, (int, float)):
            changes["fuel_capacity_tons"] = main + reserve
    _update_state("ship", changes)


def Cargo(event: dict):
    if event.get("Vessel") != "Ship" or not isinstance(event.get("Inventory"), list):
        return
    cargo_tons = sum(
        item.get("Count", 0)
        for item in event["Inventory"]
        if isinstance(item, dict) and isinstance(item.get("Count", 0), (int, float))
    )
    _update_state("ship", {"cargo_tons": cargo_tons})


def FuelScoop(event: dict):
    if isinstance(event.get("Total"), (int, float)):
        _update_state("ship", {"fuel_tons": event["Total"]})


def Docked(event: dict):
    _update_state(
        "flight",
        {
            "flight_mode": "Docked",
            "fsd_jumps_since_docked": 0,
            "ly_traveled_since_docked": 0.0,
        },
    )


def Undocked(event: dict):
    _update_state("flight", {"flight_mode": "Normal Space"})


def Touchdown(event: dict):
    _update_state("flight", {"flight_mode": "Landed"})


def Liftoff(event: dict):
    _update_state("flight", {"flight_mode": "Normal Space"})


def SupercruiseEntry(event: dict):
    _update_state("flight", {"flight_mode": "Supercruise"})


def SupercruiseExit(event: dict):
    _update_state("flight", {"flight_mode": "Normal Space"})


def StartJump(event: dict):
    if event.get("JumpType") == "Hyperspace":
        _update_state("flight", {"flight_mode": "Hyperspace"})


def FSDJump(event: dict):
    changes = {"flight_mode": "Supercruise"}
    if not event.get("Taxi", False):
        changes["fsd_jumps_since_docked"] = (
            (_states["flight"]["fsd_jumps_since_docked"] or 0) + 1
        )
        jump_distance = event.get("JumpDist")
        if isinstance(jump_distance, (int, float)):
            changes["ly_traveled_since_docked"] = (
                (_states["flight"]["ly_traveled_since_docked"] or 0.0)
                + jump_distance
            )
    _update_state("flight", changes)


def Missions(event: dict):
    snapshot = {}
    for event_key, status in (
        ("Active", "Active"),
        ("Failed", "Failed"),
        ("Complete", "Completed"),
    ):
        for mission in event.get(event_key, []):
            if not isinstance(mission, dict) or "MissionID" not in mission:
                continue
            mission_id = str(mission["MissionID"])
            saved = _states["mission"].get(mission_id, {})
            snapshot[mission_id] = {
                **saved,
                "mission_id": mission["MissionID"],
                "name": mission.get("Name", saved.get("name")),
                "status": status,
                "expires_seconds": mission.get("Expires"),
            }
    _replace_state("mission", snapshot)


def MissionAccepted(event: dict):
    mission_id = event.get("MissionID")
    if mission_id is None:
        return
    _update_mission(
        mission_id,
        {
            "mission_id": mission_id,
            "name": event.get("LocalisedName") or event.get("Name"),
            "journal_name": event.get("Name"),
            "reward": event.get("Reward"),
            "current_step": None,
            "faction": event.get("Faction"),
            "destination": _mission_destination(event),
            "status": "Active",
        },
    )


def MissionRedirected(event: dict):
    mission_id = event.get("MissionID")
    if mission_id is None:
        return
    current = _states["mission"].get(str(mission_id), {})
    destination = {
        **current.get("destination", {}),
        **_present_values(
            {
                "system": event.get("NewDestinationSystem"),
                "station": event.get("NewDestinationStation"),
                "settlement": event.get("NewDestinationSettlement"),
            }
        ),
    }
    changes = {
        "mission_id": mission_id,
        "destination": destination,
        "status": "Active",
    }
    if event.get("Name") is not None:
        changes["journal_name"] = event["Name"]
    _update_mission(mission_id, changes)


def MissionCompleted(event: dict):
    _finish_mission(event, "Completed")


def MissionFailed(event: dict):
    _finish_mission(event, "Failed")


def MissionAbandoned(event: dict):
    _finish_mission(event, "Abandoned")


def _finish_mission(event: dict, status: str):
    mission_id = event.get("MissionID")
    if mission_id is None:
        return
    changes = {"mission_id": mission_id, "status": status}
    if event.get("Name") is not None:
        changes["journal_name"] = event["Name"]
    if event.get("Reward") is not None:
        changes["reward"] = event["Reward"]
    if event.get("Faction") is not None:
        changes["faction"] = event["Faction"]
    destination_changes = _present_values(_mission_destination(event))
    if destination_changes:
        current = _states["mission"].get(str(mission_id), {})
        changes["destination"] = {
            **current.get("destination", {}),
            **destination_changes,
        }
    _update_mission(mission_id, changes)


def _mission_destination(event: dict) -> dict:
    return {
        "system": event.get("DestinationSystem"),
        "station": event.get("DestinationStation"),
        "settlement": event.get("DestinationSettlement"),
    }


def _update_mission(mission_id, changes: dict):
    mission_key = str(mission_id)
    current = _states["mission"].get(mission_key, {})
    updated = {**current, **changes}
    if current == updated:
        return
    _states["mission"][mission_key] = updated
    _save_state("mission")


def _update_state(state_name: str, changes: dict):
    changes = _present_values(changes)
    if not changes:
        return
    current = _states[state_name]
    if all(current.get(key) == value for key, value in changes.items()):
        return
    current.update(changes)
    _save_state(state_name)


def _replace_state(state_name: str, value: dict):
    if _states[state_name] == value:
        return
    _states[state_name] = value
    _save_state(state_name)


def _save_state(state_name: str):
    if _database is None:
        raise RuntimeError("State Systems must be initialized with the shared database")
    _database.save_state(state_name, _states[state_name])


def _present_values(values: dict) -> dict:
    return {key: value for key, value in values.items() if value is not None}


def _flag(flags: int, value: int) -> bool:
    return bool(flags & value)


def _flight_mode_from_flags(flags: int) -> str:
    if _flag(flags, DOCKED):
        return "Docked"
    if _flag(flags, LANDED):
        return "Landed"
    if _flag(flags, FSD_JUMP):
        return "Hyperspace"
    if _flag(flags, SUPERCRUISE):
        return "Supercruise"
    return "Normal Space"


def _vehicle_location_from_flags(flags: int, flags2: int) -> str | None:
    if _flag(flags2, ON_FOOT):
        return "On Foot"
    if _flag(flags, IN_SRV):
        return "SRV"
    if _flag(flags, IN_FIGHTER):
        return "Fighter"
    if flags2 & (IN_MULTICREW | TELEPRESENCE_MULTICREW | PHYSICAL_MULTICREW):
        return "Co-Pilot"
    if _flag(flags, IN_MAIN_SHIP):
        return "Piloting"
    return None
