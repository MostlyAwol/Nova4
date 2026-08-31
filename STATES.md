# State Section

Ship
- All things about the ship

	Nightvision On/Off
	Landing Gear Up/Down
	Lights On/Off
	Silent Running On/Off
	Hard Points Deployed Yes/No
	HUD Mode Analysis/Combat
	Shields Up Yes/No
	Flight Assist On/Off
	System Pips
	Engine Pips
	Weapon Pips
	Cargo in Tons
	Fuel in Tons
	Fuel Total in Tons
	In a Wing Yes/No
	Fuel Scooping Yes/No
	Mass Locked Yes/No
	Cargo Scoop Deployed Yes/No
	FSD Charging Yes/No
	FSD Cooldown Yes/No
	Overheating Yes/No
	Interdicted Yes/No
	Legal State (Clean, Wanted)
	
Nova
- All things related to Nova that isn't a mood

	Task Mode (idle, navigation, analysis, combat, research - based on the event being ran)
	Processing Load 0.0 to 1.0 - (Computed when events happen that she processes. This is not simulated as much as just plays with math to add flavor to Nova. Higher processing loads means more stress and shorter replies. Lowers over time much in the same way it increases. Should never hit 1.0 or 0.0 and flutter slowly towards one end or the other. Again this is just some deminishing returns math to make it looks like Nova is processing data and not serious)
	Sass Level 0.0 to 1.0 (For now just set to 1.0 as I figure out what should affect this.)
	Energy Level 0.0 to 1.0 (For now just set to 1.0 as I figure out what should affect this.)

Flight
- All things related to the ship in 3d space!

	Flight Mode (Normal Space, Supercruise, Hyperspace, Orbit, Docked, Landed)
	Danger Level (0.0 to 1.0 how much danger the current area is)
	Current Mission Context (mining, exploration, bounty hunting, combat, trading, building, etc.)
	System Type (Government Type with anarchy without a population become unpopulated)
	System Name
	Closest Body
	Closest Station
	FSD Jumps since docked
	LY traveled since docked
	Distance from Sol

Mission
- All things about Missions (Actually in Game Missions)

	Name
	Reward
	Current Step
	Faction
	Destination
	Completed/Failed/Abandon

CMDR
- All things about the Commanders

	Name
	Location in Relation to the ship (Piloting, Co-Pilot, SRV, Fighter, Nomad, Rhino, On Foot)
	Credits    