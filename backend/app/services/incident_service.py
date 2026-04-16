"""
Incident Service — Layer 2

All business logic and lifecycle rules live here.
This layer is pure Python — no HTTP, no direct SQLAlchemy queries.
It orchestrates the repository and raises domain-level errors that
the API layer translates into HTTP responses.
"""

from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.incident import Incident, IncidentStatus
from app.repositories import incident_repo
from app.schemas.incident import (
    AcknowledgeRequest,
    IncidentCreate,
    IncidentFilters,
    PaginatedIncidents,
    IncidentResponse,
)


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------

async def create_incident(
    db: AsyncSession,
    data: IncidentCreate,
) -> Incident:
    """
    Persist a new incident from the detection system.

    No business rules to enforce here — every inbound event from
    the detection system is valid by definition. Validation is handled
    entirely by the Pydantic schema (IncidentCreate).
    """
    return await incident_repo.insert(db, data)


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------

async def list_incidents(
    db: AsyncSession,
    filters: IncidentFilters,
) -> PaginatedIncidents:
    """
    Return a filtered, sorted, paginated list of incidents.
    Wraps the raw (items, total) tuple from the repo into the response schema.
    """
    items, total = await incident_repo.get_many(db, filters)
    return PaginatedIncidents(
        total=total,
        page=filters.page,
        page_size=filters.page_size,
        items=[IncidentResponse.model_validate(i) for i in items],
    )


async def get_incident(
    db: AsyncSession,
    incident_id: str,
) -> Incident:
    """
    Fetch a single incident by ID.
    Raises 404 if not found — used by both the detail endpoint
    and as a shared lookup before acknowledge / resolve.
    """
    incident = await incident_repo.get_by_id(db, incident_id)
    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found",
        )
    return incident


# ---------------------------------------------------------------------------
# Lifecycle transitions
# ---------------------------------------------------------------------------

async def acknowledge_incident(
    db: AsyncSession,
    incident_id: str,
    payload: AcknowledgeRequest,
) -> Incident:
    """
    Transition an incident from NEW → ACKNOWLEDGED.

    Rules:
    - Must currently be NEW. Already ACKNOWLEDGED or RESOLVED → 409.
    - Stamps acknowledged_at server-side (never trusted from caller).
    - acknowledged_by is optional (auth not yet implemented).
    """
    incident = await get_incident(db, incident_id)

    if incident.status == IncidentStatus.ACKNOWLEDGED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Incident is already acknowledged",
        )
    if incident.status == IncidentStatus.RESOLVED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Incident is already resolved — cannot acknowledge",
        )

    return await incident_repo.update_status(
        db,
        incident,
        IncidentStatus.ACKNOWLEDGED,
        acknowledged_by=payload.acknowledged_by,
    )


async def resolve_incident(
    db: AsyncSession,
    incident_id: str,
) -> Incident:
    """
    Transition an incident from ACKNOWLEDGED → RESOLVED.

    Rules:
    - Must currently be ACKNOWLEDGED. Skipping acknowledge → 409.
    - Already RESOLVED → 409.
    - Stamps resolved_at server-side.
    """
    incident = await get_incident(db, incident_id)

    if incident.status == IncidentStatus.NEW:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Incident must be acknowledged before it can be resolved",
        )
    if incident.status == IncidentStatus.RESOLVED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Incident is already resolved",
        )

    return await incident_repo.update_status(
        db,
        incident,
        IncidentStatus.RESOLVED,
    )


# ---------------------------------------------------------------------------
# WebSocket seed
# ---------------------------------------------------------------------------

async def get_recent_incidents(
    db: AsyncSession,
    limit: int = 20,
) -> list[IncidentResponse]:
    """
    Return the most recent N incidents for seeding a newly connected
    WebSocket client. Returns serialized response objects ready to broadcast.
    """
    items = await incident_repo.get_recent(db, limit)
    return [IncidentResponse.model_validate(i) for i in items]
