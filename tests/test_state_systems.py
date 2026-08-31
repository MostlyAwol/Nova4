import tempfile
import unittest
from pathlib import Path

from nova4 import state_systems
from nova4.database import Database


class StateSystemsTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database = Database(
            Path(self.temporary_directory.name) / "nova4.sqlite3"
        )
        state_systems.initialize(self.database)

    def tearDown(self):
        self.database.close()
        self.temporary_directory.cleanup()

    def test_load_game_updates_and_persists_only_cmdr_and_ship(self):
        state_systems.process(
            {
                "event": "LoadGame",
                "Commander": "Avery",
                "Credits": 123456,
                "Ship": "Cobra Mk III",
                "ShipID": 7,
                "ShipName": "Wayfinder",
                "ShipIdent": "NV-04",
                "FuelLevel": 12.5,
                "FuelCapacity": 16,
            }
        )

        names = {
            row["name"]
            for row in self.database.connection.execute("SELECT name FROM states")
        }
        self.assertEqual(names, {"cmdr", "ship"})
        self.assertEqual(state_systems.get_state("cmdr")["name"], "Avery")
        self.assertEqual(state_systems.get_state("ship")["ship_id"], 7)

        state_systems.initialize(self.database)
        self.assertEqual(state_systems.get_state("cmdr")["credits"], 123456)
        self.assertEqual(state_systems.get_state("ship")["ship_name"], "Wayfinder")

    def test_status_updates_ship_flight_and_cmdr(self):
        flags = (
            state_systems.IN_MAIN_SHIP
            | state_systems.SUPERCRUISE
            | state_systems.SHIELDS_UP
            | state_systems.NIGHT_VISION
            | state_systems.IN_DANGER
        )
        state_systems.process_status(
            {
                "Flags": flags,
                "Flags2": 0,
                "Pips": [4, 6, 2],
                "Fuel": {"FuelMain": 10.5, "FuelReservoir": 0.5},
                "Cargo": 8,
                "LegalState": "Clean",
                "Balance": 9000,
            }
        )

        ship = state_systems.get_state("ship")
        flight = state_systems.get_state("flight")
        cmdr = state_systems.get_state("cmdr")
        self.assertTrue(ship["night_vision"])
        self.assertTrue(ship["shields_up"])
        self.assertEqual(ship["system_pips"], 2.0)
        self.assertEqual(ship["engine_pips"], 3.0)
        self.assertEqual(ship["weapon_pips"], 1.0)
        self.assertEqual(ship["fuel_tons"], 11.0)
        self.assertEqual(flight["flight_mode"], "Supercruise")
        self.assertEqual(flight["danger_level"], 1.0)
        self.assertEqual(cmdr["vehicle_location"], "Piloting")
        self.assertEqual(cmdr["credits"], 9000)

    def test_flight_events_track_jumps_until_docked(self):
        state_systems.process(
            {"event": "FSDJump", "JumpDist": 12.25, "Taxi": False}
        )
        state_systems.process(
            {"event": "FSDJump", "JumpDist": 4.75, "Taxi": False}
        )

        flight = state_systems.get_state("flight")
        self.assertEqual(flight["fsd_jumps_since_docked"], 2)
        self.assertEqual(flight["ly_traveled_since_docked"], 17.0)
        self.assertEqual(flight["flight_mode"], "Supercruise")

        state_systems.process({"event": "Docked"})
        flight = state_systems.get_state("flight")
        self.assertEqual(flight["flight_mode"], "Docked")
        self.assertEqual(flight["fsd_jumps_since_docked"], 0)
        self.assertEqual(flight["ly_traveled_since_docked"], 0.0)

    def test_mission_lifecycle_is_kept_by_mission_id(self):
        state_systems.process(
            {
                "event": "MissionAccepted",
                "MissionID": 42,
                "LocalisedName": "Deliver medicine",
                "Name": "Mission_Delivery_name",
                "Reward": 50000,
                "Faction": "Nova Foundation",
                "DestinationSystem": "Sol",
                "DestinationStation": "Galileo",
            }
        )
        state_systems.process(
            {
                "event": "MissionRedirected",
                "MissionID": 42,
                "NewDestinationSystem": "Alpha Centauri",
                "NewDestinationStation": "Hutton Orbital",
            }
        )
        state_systems.process(
            {"event": "MissionCompleted", "MissionID": 42, "Reward": 55000}
        )

        mission = state_systems.get_state("mission")["42"]
        self.assertEqual(mission["name"], "Deliver medicine")
        self.assertEqual(mission["journal_name"], "Mission_Delivery_name")
        self.assertIsNone(mission["current_step"])
        self.assertEqual(mission["destination"]["system"], "Alpha Centauri")
        self.assertEqual(mission["status"], "Completed")
        self.assertEqual(mission["reward"], 55000)

    def test_unchanged_state_is_not_written_again(self):
        event = {"event": "Commander", "Name": "Avery"}
        state_systems.process(event)
        changes_after_first_event = self.database.connection.total_changes

        state_systems.process(event)

        self.assertEqual(
            self.database.connection.total_changes, changes_after_first_event
        )

    def test_returned_state_is_not_the_working_dictionary(self):
        ship = state_systems.get_state("ship")
        ship["fuel_tons"] = 999

        self.assertIsNone(state_systems.get_state("ship")["fuel_tons"])
