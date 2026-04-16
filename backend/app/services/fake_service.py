"""
Fake Service — Layer 2

Generates realistic randomized traffic incidents for the Test Panel.
Produces an IncidentCreate schema that flows through the exact same
create path as a real detection system event (insert → broadcast).

Nothing here touches the DB or HTTP — it just builds the payload.
"""

import random
from datetime import datetime, timezone, timedelta

from app.models.incident import IncidentType, Severity, RoadDirection
from app.schemas.incident import IncidentCreate, FakeIncidentRequest


# ---------------------------------------------------------------------------
# Data pools — realistic highway network and camera naming conventions
# ---------------------------------------------------------------------------

_HIGHWAYS = [
    "I-95", "I-405", "I-10", "I-80", "I-5",
    "I-90", "US-101", "I-285", "I-495", "I-75",
]

_DIRECTIONS = list(RoadDirection)

# Per-type description templates — {direction} filled at generation time
_DESCRIPTIONS: dict[IncidentType, list[str]] = {
    IncidentType.STOPPED_VEHICLE: [
        "Vehicle stopped in live lane, hazard lights not active",
        "Truck stalled across lane 2 and shoulder, blocking traffic",
        "Sedan stopped on shoulder with hood open — possible breakdown",
        "Vehicle stopped mid-lane, occupants appear to have exited",
        "Bus stopped in active lane, door open, passengers visible",
    ],
    IncidentType.DEBRIS: [
        "Large debris field detected across lanes 1 and 2",
        "Fallen cargo — boxes scattered across right lane",
        "Tire tread debris in center lane, vehicles swerving",
        "Metal object detected in live lane — likely fallen from truck",
        "Tree branch across shoulder and right lane",
    ],
    IncidentType.CONGESTION: [
        "Abnormal slowdown — traffic reduced to under 10 mph",
        "Queue building rapidly, tail extending past mile marker",
        "Stop-and-go traffic detected across all lanes",
        "Congestion onset — average speed dropped 60% in 2 minutes",
        "Shockwave propagation detected — standstill forming",
    ],
    IncidentType.WRONG_WAY_DRIVER: [
        "Vehicle travelling against traffic at high speed",
        "Wrong-way driver detected — multiple vehicles taking evasive action",
        "Headlights visible in opposing direction on divided highway",
        "Vehicle entered highway via exit ramp — now in oncoming lanes",
        "Wrong-way vehicle detected — speed estimated 70 mph",
    ],
    IncidentType.ACCIDENT: [
        "Multi-vehicle collision detected — vehicles across lanes 1 and 2",
        "Rear-end collision — two vehicles stopped blocking lane",
        "Side-impact collision detected near median",
        "Vehicle vs. barrier — single vehicle incident, airbags deployed",
        "Three-vehicle pile-up detected — lane blockage confirmed",
    ],
}

# Severity weights per incident type — reflects real-world urgency distribution
_SEVERITY_WEIGHTS: dict[IncidentType, list[tuple[Severity, int]]] = {
    IncidentType.STOPPED_VEHICLE: [
        (Severity.LOW, 20), (Severity.MEDIUM, 40),
        (Severity.HIGH, 30), (Severity.CRITICAL, 10),
    ],
    IncidentType.DEBRIS: [
        (Severity.LOW, 10), (Severity.MEDIUM, 45),
        (Severity.HIGH, 35), (Severity.CRITICAL, 10),
    ],
    IncidentType.CONGESTION: [
        (Severity.LOW, 35), (Severity.MEDIUM, 40),
        (Severity.HIGH, 20), (Severity.CRITICAL, 5),
    ],
    IncidentType.WRONG_WAY_DRIVER: [
        (Severity.LOW, 0), (Severity.MEDIUM, 5),
        (Severity.HIGH, 25), (Severity.CRITICAL, 70),
    ],
    IncidentType.ACCIDENT: [
        (Severity.LOW, 5), (Severity.MEDIUM, 25),
        (Severity.HIGH, 45), (Severity.CRITICAL, 25),
    ],
}

# Approximate GPS bounding boxes for each highway (lat_min, lat_max, lng_min, lng_max)
_HIGHWAY_BOUNDS: dict[str, tuple[float, float, float, float]] = {
    "I-95":  (25.7, 47.4, -80.2, -67.0),
    "I-405": (33.7, 47.7, -122.4, -117.9),
    "I-10":  (29.9, 34.0, -118.4, -79.9),
    "I-80":  (37.8, 41.2, -122.4, -74.0),
    "I-5":   (32.5, 48.9, -123.0, -117.1),
    "I-90":  (42.3, 47.6, -122.3, -73.9),
    "US-101":(34.0, 48.5, -124.0, -117.2),
    "I-285": (33.6, 33.9, -84.6,  -84.1),
    "I-495": (38.8, 42.4, -76.5,  -70.9),
    "I-75":  (25.7, 42.5, -84.5,  -80.1),
}


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _weighted_choice(weighted: list[tuple[Severity, int]]) -> Severity:
    population = [s for s, w in weighted for _ in range(w)]
    return random.choice(population)


def _camera_id(highway: str, mile: float) -> str:
    """Generate a plausible camera ID from highway name and mile marker."""
    tag = highway.replace("-", "").replace("/", "")
    return f"CAM-{tag}-{int(mile):03d}"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_fake_incident(request: FakeIncidentRequest) -> IncidentCreate:
    """
    Build a realistic IncidentCreate payload.

    - If request.type is provided, use it; otherwise pick randomly.
    - If request.severity is provided, use it; otherwise use the
      type-weighted distribution (wrong-way drivers skew CRITICAL, etc.).
    - All location/camera data is randomized but geographically plausible.
    - detected_at is set to "now minus a small random lag" to simulate
      the processing delay between camera detection and API ingestion.
    """
    # --- Incident type ------------------------------------------------------
    incident_type: IncidentType = (
        request.type if request.type else random.choice(list(IncidentType))
    )

    # --- Severity -----------------------------------------------------------
    if request.severity:
        severity = request.severity
    else:
        severity = _weighted_choice(_SEVERITY_WEIGHTS[incident_type])

    # --- Location -----------------------------------------------------------
    highway   = random.choice(_HIGHWAYS)
    mile      = round(random.uniform(1.0, 299.9), 1)
    direction = random.choice(_DIRECTIONS)

    bounds    = _HIGHWAY_BOUNDS[highway]
    latitude  = round(random.uniform(bounds[0], bounds[1]), 6)
    longitude = round(random.uniform(bounds[2], bounds[3]), 6)

    # --- Camera -------------------------------------------------------------
    camera_id = _camera_id(highway, mile)

    # --- Description --------------------------------------------------------
    description = random.choice(_DESCRIPTIONS[incident_type])

    # --- Timestamps ---------------------------------------------------------
    # detected_at lags behind now by 1–15 seconds (simulates processing delay)
    lag         = timedelta(seconds=random.randint(1, 15))
    detected_at = datetime.now(timezone.utc) - lag

    return IncidentCreate(
        type        = incident_type,
        severity    = severity,
        description = description,
        highway     = highway,
        mile_marker = mile,
        direction   = direction,
        latitude    = latitude,
        longitude   = longitude,
        camera_id   = camera_id,
        image_url   = None,   # no snapshot in fake events
        detected_at = detected_at,
    )
