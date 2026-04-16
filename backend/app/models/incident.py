import uuid
import enum
from datetime import datetime, timezone

from sqlalchemy import (
    Column, String, Float, DateTime, Enum as SAEnum, Text
)
from sqlalchemy.dialects.sqlite import CHAR

from app.db.session import Base


# ---------------------------------------------------------------------------
# Enums — defined as Python enums, used by both SQLAlchemy and Pydantic
# ---------------------------------------------------------------------------

class IncidentType(str, enum.Enum):
    STOPPED_VEHICLE  = "STOPPED_VEHICLE"   # vehicle stopped in lane or shoulder
    DEBRIS           = "DEBRIS"            # object on road surface
    CONGESTION       = "CONGESTION"        # abnormal traffic slowdown
    WRONG_WAY_DRIVER = "WRONG_WAY_DRIVER"  # vehicle against traffic
    ACCIDENT         = "ACCIDENT"          # collision detected


class Severity(str, enum.Enum):
    LOW      = "LOW"       # monitor only
    MEDIUM   = "MEDIUM"    # warrants attention
    HIGH     = "HIGH"      # likely needs response team
    CRITICAL = "CRITICAL"  # immediate dispatch required


class IncidentStatus(str, enum.Enum):
    NEW          = "NEW"           # just ingested, not yet seen
    ACKNOWLEDGED = "ACKNOWLEDGED"  # operator is handling
    RESOLVED     = "RESOLVED"      # situation cleared


class RoadDirection(str, enum.Enum):
    NORTHBOUND = "NORTHBOUND"
    SOUTHBOUND = "SOUTHBOUND"
    EASTBOUND  = "EASTBOUND"
    WESTBOUND  = "WESTBOUND"
    UNKNOWN    = "UNKNOWN"


# ---------------------------------------------------------------------------
# Helper — UTC now (used for server-side timestamp defaults)
# ---------------------------------------------------------------------------

def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# ORM Model
# ---------------------------------------------------------------------------

class Incident(Base):
    __tablename__ = "incidents"

    # --- Identity -----------------------------------------------------------
    id = Column(
        CHAR(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
        nullable=False,
    )

    # --- What happened ------------------------------------------------------
    type = Column(
        SAEnum(IncidentType, values_callable=lambda e: [i.value for i in e]),
        nullable=False,
    )
    severity = Column(
        SAEnum(Severity, values_callable=lambda e: [i.value for i in e]),
        nullable=False,
    )
    description = Column(String(500), nullable=False)

    # --- Where --------------------------------------------------------------
    highway     = Column(String(20),  nullable=False)
    mile_marker = Column(Float,        nullable=False)
    direction   = Column(
        SAEnum(RoadDirection, values_callable=lambda e: [i.value for i in e]),
        nullable=False,
    )
    latitude    = Column(Float, nullable=False)
    longitude   = Column(Float, nullable=False)

    # --- Which camera -------------------------------------------------------
    camera_id = Column(String(50),  nullable=False)
    image_url = Column(String(500), nullable=True)   # not always produced

    # --- Lifecycle status ---------------------------------------------------
    status = Column(
        SAEnum(IncidentStatus, values_callable=lambda e: [i.value for i in e]),
        nullable=False,
        default=IncidentStatus.NEW,
    )

    # --- Timestamps (all UTC) -----------------------------------------------
    # detected_at — supplied by the detection system (camera clock)
    detected_at = Column(DateTime(timezone=True), nullable=False)

    # created_at — stamped by the API on ingestion; never supplied by caller
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
    )

    # acknowledged_at / resolved_at — stamped during lifecycle transitions
    acknowledged_at = Column(DateTime(timezone=True), nullable=True)
    resolved_at     = Column(DateTime(timezone=True), nullable=True)

    # acknowledged_by — nullable for now; ready for when auth is added
    acknowledged_by = Column(String(100), nullable=True)

    def __repr__(self) -> str:
        return (
            f"<Incident id={self.id!r} type={self.type!r} "
            f"severity={self.severity!r} status={self.status!r}>"
        )
