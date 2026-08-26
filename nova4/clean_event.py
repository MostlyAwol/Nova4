import math
"""Fix and normalize journal data before other systems see it."""

def ConvertShipType(ShipType: str) -> str:
    fdships = {
        'sidewinder': 'Sidewinder',
        'eagle': 'Eagle',
        'hauler': 'Hauler',
        'adder': 'Adder',
        'empire_eagle': 'Imperial Eagle',
        'viper': 'Viper Mk III',
        'cobramkiii': 'Cobra Mk III',
        'viper_mkiv': 'Viper Mk IV',
        'diamondback': 'Diamondback Scout',
        'cobramkiv': 'Cobra Mk IV',
        'type6': 'Type-6 Transporter',
        'dolphin': 'Dolphin',
        'diamondbackxl': 'Diamondback Explorer',
        'empire_courier': 'Imperial Courier',
        'independant_trader': 'Keelback',
        'asp_scout': 'Asp Scout',
        'vulture': 'Vulture',
        'asp': 'Asp Explorer',
        'federation_dropship': 'Federal Dropship',
        'type7': 'Type-7 Transporter',
        'typex': 'Alliance Chieftain',
        'federation_dropship_mkii': 'Federal Assault Ship',
        'empire_trader': 'Imperial Clipper',
        'typex_2': 'Alliance Crusader',
        'typex_3': 'Alliance Challenger',
        'federation_gunship': 'Federal Gunship',
        'krait_light': 'Krait Phantom',
        'krait_mkii': 'Krait Mk II',
        'orca': 'Orca',
        'ferdelance': 'Fer-de-Lance',
        'mamba': 'Mamba',
        'python': 'Python',
        'type9': 'Type-9 Heavy',
        'belugaliner': 'Beluga Liner',
        'type9_military': 'Type-10 Defender',
        'anaconda': 'Anaconda',
        'federation_corvette': 'Federal Corvette',
        'cutter': 'Imperial Cutter',
        'python_nx': 'Python Mk II',
        'type8': 'Type-8 Transporter',
        'mandalay': 'Mandalay',
        'cobramkv': 'Cobra Mk V',
        'corsair': 'Corsair',
        'panthermkii': 'Panther Clipper Mk II',
        'type-11 prospector': 'Type-11 Prospector',
        'lakonminer': 'Type-11 Prospector',
        'explorer_nx': 'Caspian Explorer',
        'testbuggy': 'SRV Scarab',
        'explorationsuit_class5': "Artmis Suit",
        'smallcombat01_nx': "Kestral Mk II",
        'mediumtransport01': "Lynx Highliner",
        'lander01': "Nomad",
        'suit': "Artmis Suit"
    }
    NewShipType = fdships.get(ShipType.lower(), ShipType)
    return NewShipType

def process(event: dict) -> dict:
    handler = globals().get(event.get("event"))
    if callable(handler) and handler is not process:
        handler(event)
    return event


# Add event-name handlers here as known Frontier fixes are implemented, e.g.:
# def FSDJump(event):
#     ...
def CodexEntry(event):
    #Need to add Body and BodyID to the event
    #event.update({"Body" : VARS.BodyName})
    pass

def ScanOrganic(event):
    #Need to add SystemName to the event if not there
    #Will require STATE/MAP system to be in place to use
    #event.update({"BodyId" : event.get('Body')})
    #event.update({"SystemName" : VARS.SystemName})
    #event['Body'] = VARS.BodyName
    pass

def ShipyardSwap(event):
    #StoreOldShip updated to be Clean Name
    OldShipType = ConvertShipType(event.get("StoreOldShip"))
    event.update({"StoreOldShip": OldShipType})
    NewShipType = ConvertShipType(event.get("ShipType"))
    event.update({"ShipType": NewShipType})

def Scan(event):
    SurfaceGravity = event.get("SurfaceGravity")
    if SurfaceGravity is not None:
        event.update({"SurfaceGravity": SurfaceGravity / 9.80665})
    SurfacePressure = event.get("SurfacePressure")
    if SurfacePressure is not None:
        event.update({"SurfacePressure": SurfacePressure / 101325})
    AxialTilt = event.get("AxialTilt")
    if AxialTilt is not None:
        event.update({"AxialTilt": AxialTilt * 180 / math.pi})

