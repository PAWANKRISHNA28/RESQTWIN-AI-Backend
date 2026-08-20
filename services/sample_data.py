DEMO_CENTER = {"lat": 13.0827, "lng": 80.2707, "name": "Zone A Command Area"}

RISK_ZONES = [
    {
        "id": "zone-a-high",
        "name": "Zone A - Riverside",
        "risk": "HIGH",
        "center": [13.0872, 80.2748],
        "radius": 650,
        "description": "Prototype flood-affected zone based on demo intelligence.",
    },
    {
        "id": "zone-b-medium",
        "name": "Zone B - Low Lying Ward",
        "risk": "MEDIUM",
        "center": [13.0760, 80.2650],
        "radius": 500,
        "description": "Prototype watch zone; rainfall and proximity elevate risk.",
    },
]

RELIEF_CAMPS = [
    {
        "id": 1,
        "name": "Green Field Relief Camp",
        "latitude": 13.0915,
        "longitude": 80.2585,
        "capacity": 500,
        "occupancy": 210,
        "status": "OPEN",
        "risk_level": "LOW",
    },
    {
        "id": 2,
        "name": "North Community Shelter",
        "latitude": 13.0990,
        "longitude": 80.2830,
        "capacity": 350,
        "occupancy": 320,
        "status": "LIMITED",
        "risk_level": "LOW",
    },
    {
        "id": 3,
        "name": "Central School Relief Camp",
        "latitude": 13.0685,
        "longitude": 80.2520,
        "capacity": 420,
        "occupancy": 130,
        "status": "OPEN",
        "risk_level": "LOW",
    },
]

HOSPITALS = [
    {
        "id": 1,
        "name": "City Emergency Hospital",
        "latitude": 13.0728,
        "longitude": 80.2812,
        "emergency_available": True,
        "contact": "+91 00000 10001",
    },
    {
        "id": 2,
        "name": "Metro General Hospital",
        "latitude": 13.0945,
        "longitude": 80.2508,
        "emergency_available": True,
        "contact": "+91 00000 10002",
    },
]

BLOCKED_ROADS = [
    {
        "id": "BR-01",
        "name": "River Link Road",
        "from": [13.0834, 80.2666],
        "to": [13.0878, 80.2732],
        "risk": "HIGH",
    },
    {
        "id": "BR-02",
        "name": "Canal Service Road",
        "from": [13.0782, 80.2710],
        "to": [13.0820, 80.2760],
        "risk": "HIGH",
    },
]

ALERTS = [
    {
        "id": 1,
        "severity": "HIGH",
        "title": "Flood intelligence active in Zone A",
        "message": "Avoid marked high-risk roads. Verify local authority instructions.",
    },
    {
        "id": 2,
        "severity": "MEDIUM",
        "title": "Heavy rainfall watch",
        "message": "Prototype weather conditions may increase localized flood risk.",
    },
]

DEMO_WEATHER = {
    "temperature_c": 28.4,
    "rainfall_mm": 42.0,
    "wind_speed_kmh": 24.0,
    "humidity_percent": 88,
    "condition": "Heavy rain",
    "source": "demo",
}

ROUTE_NODES = {
    "Command Center": [13.0827, 80.2707],
    "North Junction": [13.0940, 80.2700],
    "West Junction": [13.0830, 80.2550],
    "South Junction": [13.0690, 80.2700],
    "East Junction": [13.0830, 80.2880],
    "Green Field Relief Camp": [13.0915, 80.2585],
    "City Emergency Hospital": [13.0728, 80.2812],
}

# (from, to, distance_km, risk_penalty). Higher risk_penalty discourages unsafe segments.
ROUTE_EDGES = [
    ("Command Center", "North Junction", 1.4, 9.0),
    ("Command Center", "West Junction", 1.7, 0.5),
    ("Command Center", "South Junction", 1.6, 1.0),
    ("Command Center", "East Junction", 1.9, 12.0),
    ("North Junction", "Green Field Relief Camp", 1.6, 0.2),
    ("West Junction", "Green Field Relief Camp", 1.5, 0.1),
    ("West Junction", "South Junction", 2.1, 0.2),
    ("South Junction", "City Emergency Hospital", 1.4, 0.1),
    ("East Junction", "City Emergency Hospital", 1.6, 0.2),
    ("South Junction", "East Junction", 2.0, 0.6),
]
