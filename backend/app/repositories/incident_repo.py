"""
Incident Repository — Layer 3

All database access lives here. No business logic, no HTTP concerns.
Every method accepts an AsyncSession injected from the service layer.
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select, func, asc, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.incident import Incident, IncidentStatus, Severity
from app.schemas.incident import IncidentCreate, IncidentFilters


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# Severity has a natural order that doesn't match alphabetical — define it
# so we can sort by urgency (CRITICAL first when desc).
_SEVERITY_ORDER = {
    Severity.LOW:      1,
    Severity.MEDIUM:   2,
    Severity.HIGH:     3,
    Severity.CRITICAL: 4,
}


def _sort_column(sort_by: str):
    """Return the SQLAlchemy column expression for the requested sort field."""
    if sort_by == "severity":
        # SQLite has no native enum ordering — use CASE to map to integers
        from sqlalchemy import case
        return case(
            (Incident.severity == Severity.CRITICAL, 4),
            (Incident.severity == Severity.HIGH,     3),
            (Incident.severity == Severity.MEDIUM,   2),
            (Incident.severity == Severity.LOW,      1),
            else_=0,
        )
    if sort_by == "created_at":
        return Incident.created_at
    # default
    return Incident.detected_at


def _status_priority():
    """
    CASE expression that pushes RESOLVED incidents to the end of any result set.
    NEW=0, ACKNOWLEDGED=1 sort before RESOLVED=2 regardless of the primary sort.
    """
    from sqlalchemy import case
    return case(
        (Incident.status == IncidentStatus.NEW,          0),
        (Incident.status == IncidentStatus.ACKNOWLEDGED, 1),
        (Incident.status == IncidentStatus.RESOLVED,     2),
        else_=0,
    )


# ---------------------------------------------------------------------------
# Write operations
# ---------------------------------------------------------------------------

async def insert(db: AsyncSession, data: IncidentCreate) -> Incident:
    """
    Persist a new incident.

    - id and created_at are generated here (server-side, not from caller).
    - detected_at comes from the caller (camera clock).
    - status defaults to NEW.
    """
    incident = Incident(
        id          = str(uuid.uuid4()),
        type        = data.type,
        severity    = data.severity,
        description = data.description,
        highway     = data.highway,
        mile_marker = data.mile_marker,
        direction   = data.direction,
        latitude    = data.latitude,
        longitude   = data.longitude,
        camera_id   = data.camera_id,
        image_url   = data.image_url,
        detected_at = data.detected_at,
        created_at  = _utcnow(),         # server-stamped
        status      = IncidentStatus.NEW,
    )
    db.add(incident)
    await db.flush()   # assigns DB state without committing — commit happens in get_db()
    await db.refresh(incident)
    return incident


async def update_status(
    db: AsyncSession,
    incident: Incident,
    new_status: IncidentStatus,
    *,
    acknowledged_by: Optional[str] = None,
) -> Incident:
    """
    Transition an incident to a new status and stamp the appropriate timestamp.

    Caller (service layer) is responsible for validating the transition is legal
    before calling this method.
    """
    incident.status = new_status

    if new_status == IncidentStatus.ACKNOWLEDGED:
        incident.acknowledged_at = _utcnow()
        incident.acknowledged_by = acknowledged_by

    elif new_status == IncidentStatus.RESOLVED:
        incident.resolved_at = _utcnow()

    await db.flush()
    await db.refresh(incident)
    return incident


# ---------------------------------------------------------------------------
# Read operations
# ---------------------------------------------------------------------------

async def get_by_id(db: AsyncSession, incident_id: str) -> Optional[Incident]:
    """Fetch a single incident by its UUID string. Returns None if not found."""
    result = await db.execute(
        select(Incident).where(Incident.id == incident_id)
    )
    return result.scalar_one_or_none()


async def get_many(
    db: AsyncSession,
    filters: IncidentFilters,
) -> tuple[list[Incident], int]:
    """
    Fetch a filtered, sorted, paginated list of incidents.

    Returns a tuple of (items, total_count).
    total_count reflects the full filtered result set (before pagination)
    so the frontend can render pagination controls correctly.
    """
    # --- Base query ---------------------------------------------------------
    base_q = select(Incident)

    # --- Apply filters -------------------------------------------------------
    if filters.type:
        base_q = base_q.where(Incident.type == filters.type)
    if filters.severity:
        base_q = base_q.where(Incident.severity == filters.severity)
    if filters.status:
        base_q = base_q.where(Incident.status == filters.status)
    if filters.highway:
        base_q = base_q.where(Incident.highway == filters.highway)

    # --- Total count (same filters, no pagination) --------------------------
    count_q = select(func.count()).select_from(base_q.subquery())
    total   = (await db.execute(count_q)).scalar_one()

    # --- Apply sort ---------------------------------------------------------
    # Primary:  status priority  — RESOLVED always floats to the bottom.
    # Secondary: user-chosen field + direction (severity/detected_at/created_at).
    # Tertiary: detected_at DESC — tiebreaker so equal-severity incidents are
    #           consistently newest-first, matching the get_recent / WS init order.
    sort_expr = _sort_column(filters.sort_by)
    direction = desc if filters.order == "desc" else asc
    base_q = base_q.order_by(
        asc(_status_priority()),
        direction(sort_expr),
        desc(Incident.detected_at),
    )

    # --- Apply pagination ---------------------------------------------------
    offset = (filters.page - 1) * filters.page_size
    base_q = base_q.offset(offset).limit(filters.page_size)

    # --- Execute ------------------------------------------------------------
    result = await db.execute(base_q)
    items  = list(result.scalars().all())

    return items, total


async def get_recent(db: AsyncSession, limit: int = 20) -> list[Incident]:
    """
    Fetch the most recent incidents for the WebSocket init seed.

    Uses the same ordering as get_many:
      1. Status priority  — RESOLVED sinks to the bottom
      2. Severity urgency — CRITICAL → LOW
      3. detected_at DESC — newest first as tiebreaker
    """
    from sqlalchemy import case
    severity_order = case(
        (Incident.severity == Severity.CRITICAL, 4),
        (Incident.severity == Severity.HIGH,     3),
        (Incident.severity == Severity.MEDIUM,   2),
        (Incident.severity == Severity.LOW,      1),
        else_=0,
    )
    result = await db.execute(
        select(Incident)
        .order_by(
            asc(_status_priority()),
            desc(severity_order),
            desc(Incident.detected_at),
        )
        .limit(limit)
    )
    return list(result.scalars().all())
