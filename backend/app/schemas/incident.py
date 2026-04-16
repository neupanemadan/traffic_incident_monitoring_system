from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator

from app.models.incident import IncidentType, Severity, IncidentStatus, RoadDirection


# ---------------------------------------------------------------------------
# Inbound — Detection system sends this when creating a real incident
# ---------------------------------------------------------------------------

class IncidentCreate(BaseModel):
    type:        IncidentType
    severity:    Severity
    description: str        = Field(..., max_length=500)
    highway:     str        = Field(..., max_length=20)
    mile_marker: float      = Field(..., ge=0)
    direction:   RoadDirection
    latitude:    float      = Field(..., ge=-90,  le=90)
    longitude:   float      = Field(..., ge=-180, le=180)
    camera_id:   str        = Field(..., max_length=50)
    image_url:   Optional[str] = Field(None, max_length=500)

    # detected_at must be provided by the caller (camera clock)
    detected_at: datetime

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Inbound — Test panel optionally overrides type / severity for fake events
# ---------------------------------------------------------------------------

class FakeIncidentRequest(BaseModel):
    type:     Optional[IncidentType] = None
    severity: Optional[Severity]     = None

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Inbound — Operator acknowledges an incident
# ---------------------------------------------------------------------------

class AcknowledgeRequest(BaseModel):
    acknowledged_by: Optional[str] = Field(None, max_length=100)

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Outbound — Full incident returned in all responses
# ---------------------------------------------------------------------------

class IncidentResponse(BaseModel):
    id:          str
    type:        IncidentType
    severity:    Severity
    status:      IncidentStatus
    description: str
    highway:     str
    mile_marker: float
    direction:   RoadDirection
    latitude:    float
    longitude:   float
    camera_id:   str
    image_url:   Optional[str]

    # All timestamps serialized as ISO-8601 UTC strings
    detected_at:     datetime
    created_at:      datetime
    acknowledged_at: Optional[datetime]
    resolved_at:     Optional[datetime]
    acknowledged_by: Optional[str]

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Outbound — Paginated list wrapper
# ---------------------------------------------------------------------------

class PaginatedIncidents(BaseModel):
    total:     int
    page:      int
    page_size: int
    items:     list[IncidentResponse]


# ---------------------------------------------------------------------------
# Query params — filtering and sorting for GET /incidents
# ---------------------------------------------------------------------------

class IncidentFilters(BaseModel):
    type:      Optional[IncidentType]    = None
    severity:  Optional[Severity]        = None
    status:    Optional[IncidentStatus]  = None
    highway:   Optional[str]             = None

    sort_by:   Literal["detected_at", "severity", "created_at"] = "detected_at"
    order:     Literal["asc", "desc"]                           = "desc"

    page:      int = Field(1,  ge=1)
    page_size: int = Field(20, ge=1, le=100)

    model_config = {"from_attributes": True}
