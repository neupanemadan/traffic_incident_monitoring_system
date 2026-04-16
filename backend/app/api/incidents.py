"""
Incidents Router — Layer 1

Thin route handlers only. Each handler:
  1. Receives and validates input via Pydantic schemas (FastAPI does this).
  2. Calls the service layer.
  3. Broadcasts via WebSocket if the DB state changed.
  4. Returns the response.

No business logic, no direct DB access here.
"""

import json
import logging
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.incident import (
    AcknowledgeRequest,
    FakeIncidentRequest,
    IncidentCreate,
    IncidentFilters,
    IncidentResponse,
    PaginatedIncidents,
)
from app.services import incident_service, fake_service
from app.models.incident import IncidentType, Severity, IncidentStatus
from app.api.websocket import manager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/incidents", tags=["Incidents"])


# ---------------------------------------------------------------------------
# Helper — serialize an ORM incident for WS broadcast
# ---------------------------------------------------------------------------

def _to_response_dict(incident) -> dict:
    return IncidentResponse.model_validate(incident).model_dump(mode="json")


# ---------------------------------------------------------------------------
# POST /api/v1/incidents  — ingest from detection system
# ---------------------------------------------------------------------------

@router.post(
    "",
    response_model=IncidentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest a new incident from the detection system",
)
async def create_incident(
    payload: IncidentCreate,
    db: AsyncSession = Depends(get_db),
):
    incident = await incident_service.create_incident(db, payload)
    await manager.broadcast("new_incident", _to_response_dict(incident))
    return incident


# ---------------------------------------------------------------------------
# POST /api/v1/incidents/fake  — test panel fake generator
# NOTE: must be declared BEFORE /{id} routes to avoid "fake" matching as id
# ---------------------------------------------------------------------------

@router.post(
    "/fake",
    response_model=IncidentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate a fake incident for testing",
)
async def create_fake_incident(
    payload: FakeIncidentRequest = FakeIncidentRequest(),
    db: AsyncSession = Depends(get_db),
):
    incident_data = fake_service.generate_fake_incident(payload)
    incident = await incident_service.create_incident(db, incident_data)
    await manager.broadcast("new_incident", _to_response_dict(incident))
    return incident


# ---------------------------------------------------------------------------
# GET /api/v1/incidents  — list with filter / sort / paginate
# ---------------------------------------------------------------------------

@router.get(
    "",
    response_model=PaginatedIncidents,
    summary="List incidents with filtering, sorting, and pagination",
)
async def list_incidents(
    db: AsyncSession = Depends(get_db),
    # Filters
    type:     Optional[IncidentType]   = Query(None, description="Filter by incident type"),
    severity: Optional[Severity]       = Query(None, description="Filter by severity"),
    status_q: Optional[IncidentStatus] = Query(None, alias="status", description="Filter by status"),
    highway:  Optional[str]            = Query(None, description="Filter by highway (exact match)"),
    # Sort
    sort_by: str = Query("detected_at", description="Sort field: detected_at | severity | created_at"),
    order:   str = Query("desc",        description="Sort direction: asc | desc"),
    # Pagination
    page:      int = Query(1,  ge=1,        description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
):
    filters = IncidentFilters(
        type=type,
        severity=severity,
        status=status_q,
        highway=highway,
        sort_by=sort_by,
        order=order,
        page=page,
        page_size=page_size,
    )
    return await incident_service.list_incidents(db, filters)


# ---------------------------------------------------------------------------
# GET /api/v1/incidents/{id}  — single incident detail
# ---------------------------------------------------------------------------

@router.get(
    "/{incident_id}",
    response_model=IncidentResponse,
    summary="Get a single incident by ID",
)
async def get_incident(
    incident_id: str,
    db: AsyncSession = Depends(get_db),
):
    return await incident_service.get_incident(db, incident_id)


# ---------------------------------------------------------------------------
# PATCH /api/v1/incidents/{id}/acknowledge  — operator acknowledges
# ---------------------------------------------------------------------------

@router.patch(
    "/{incident_id}/acknowledge",
    response_model=IncidentResponse,
    summary="Acknowledge an incident (NEW → ACKNOWLEDGED)",
)
async def acknowledge_incident(
    incident_id: str,
    payload: AcknowledgeRequest = AcknowledgeRequest(),
    db: AsyncSession = Depends(get_db),
):
    incident = await incident_service.acknowledge_incident(db, incident_id, payload)

    # Broadcast the status update to all dashboards
    await manager.broadcast(
        "incident_updated",
        {
            "id":              incident.id,
            "status":          incident.status,
            "acknowledged_at": incident.acknowledged_at.isoformat() if incident.acknowledged_at else None,
            "acknowledged_by": incident.acknowledged_by,
        },
    )
    return incident


# ---------------------------------------------------------------------------
# PATCH /api/v1/incidents/{id}/resolve  — operator resolves
# ---------------------------------------------------------------------------

@router.patch(
    "/{incident_id}/resolve",
    response_model=IncidentResponse,
    summary="Resolve an incident (ACKNOWLEDGED → RESOLVED)",
)
async def resolve_incident(
    incident_id: str,
    db: AsyncSession = Depends(get_db),
):
    incident = await incident_service.resolve_incident(db, incident_id)

    await manager.broadcast(
        "incident_updated",
        {
            "id":          incident.id,
            "status":      incident.status,
            "resolved_at": incident.resolved_at.isoformat() if incident.resolved_at else None,
        },
    )
    return incident
