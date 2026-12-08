from datetime import datetime, timedelta, timezone
import uuid
from typing import Any, Literal
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.core.auth import StaffUser, get_current_staff
from app.core.config import Settings, get_settings
from app.core.demo_store import demo_store
from app.core.supabase_client import get_supabase_admin

router = APIRouter(prefix="/api/v1/appointments", tags=["appointments"])


class BookAppointmentRequest(BaseModel):
    lead_id: str | None = None
    customer_id: str | None = None
    scheduled_at: datetime
    duration_mins: int = Field(default=30, ge=15, le=120)
    notes: str | None = None


class AppointmentUpdateRequest(BaseModel):
    status: Literal["scheduled", "completed", "cancelled", "no_show"] | None = None
    notes: str | None = None


@router.get("/slots")
def get_available_slots(
    days: int = 3,
    settings: Settings = Depends(get_settings),
) -> list[dict[str, str]]:
    """Return available 30-minute consultation slots for the next N days."""
    existing_times: set[str] = set()

    if settings.demo_mode and not settings.has_supabase:
        existing_times = {
            a["scheduled_at"][:16]
            for a in demo_store.appointments
            if a["status"] == "scheduled"
        }
    else:
        supabase = get_supabase_admin()
        res = (
            supabase.table("appointments")
            .select("scheduled_at")
            .eq("status", "scheduled")
            .execute()
        )
        existing_times = {row["scheduled_at"][:16] for row in res.data}

    slots: list[dict[str, str]] = []
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    for d in range(1, days + 1):
        day = now + timedelta(days=d)
        for hour in (10, 11, 14, 16):
            slot_dt = day.replace(hour=hour, minute=0)
            iso = slot_dt.isoformat()
            if iso[:16] not in existing_times:
                slots.append(
                    {
                        "scheduled_at": iso,
                        "label": slot_dt.strftime("%a, %b %d · %I:%M %p UTC"),
                    }
                )
    return slots


@router.post("/book", status_code=status.HTTP_201_CREATED)
def book_appointment(
    payload: BookAppointmentRequest,
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Book a consultation slot, checking for conflicts."""
    slot_iso = payload.scheduled_at.astimezone(timezone.utc).isoformat()
    now = datetime.now(timezone.utc).isoformat()

    if settings.demo_mode and not settings.has_supabase:
        conflict = any(
            a["scheduled_at"][:16] == slot_iso[:16] and a["status"] == "scheduled"
            for a in demo_store.appointments
        )
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This time slot is already booked. Please choose another.",
            )
        appt = {
            "id": str(uuid.uuid4()),
            "lead_id": payload.lead_id,
            "customer_id": payload.customer_id,
            "assigned_staff_id": None,
            "scheduled_at": slot_iso,
            "duration_mins": payload.duration_mins,
            "meeting_link": f"https://meet.google.com/devlead-{str(uuid.uuid4())[:6]}",
            "status": "scheduled",
            "notes": payload.notes or "Free project consultation",
            "created_at": now,
            "updated_at": now,
        }
        demo_store.appointments.append(appt)
        if payload.lead_id:
            demo_store.activities.append(
                {
                    "id": str(uuid.uuid4()),
                    "lead_id": payload.lead_id,
                    "customer_id": payload.customer_id,
                    "actor_type": "visitor",
                    "actor_id": None,
                    "action": "appointment_booked",
                    "details_json": {"scheduled_at": slot_iso},
                    "created_at": now,
                }
            )
        return appt

    supabase = get_supabase_admin()
    appt = (
        supabase.table("appointments")
        .insert(
            {
                "lead_id": payload.lead_id,
                "customer_id": payload.customer_id,
                "scheduled_at": slot_iso,
                "duration_mins": payload.duration_mins,
                "meeting_link": f"https://meet.google.com/devlead-{str(uuid.uuid4())[:6]}",
                "status": "scheduled",
                "notes": payload.notes or "Free project consultation",
            }
        )
        .execute()
        .data[0]
    )
    return appt


@router.get("")
def list_appointments(
    _: StaffUser = Depends(get_current_staff),
    settings: Settings = Depends(get_settings),
) -> list[dict[str, Any]]:
    if settings.demo_mode and not settings.has_supabase:
        return sorted(demo_store.appointments, key=lambda a: a["scheduled_at"])
    supabase = get_supabase_admin()
    return (
        supabase.table("appointments")
        .select("*")
        .order("scheduled_at", desc=False)
        .execute()
        .data
    )


@router.patch("/{appointment_id}")
def update_appointment(
    appointment_id: str,
    payload: AppointmentUpdateRequest,
    _: StaffUser = Depends(get_current_staff),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    updates = payload.model_dump(exclude_unset=True)
    if settings.demo_mode and not settings.has_supabase:
        for appt in demo_store.appointments:
            if appt["id"] == appointment_id:
                appt.update(updates)
                appt["updated_at"] = datetime.now(timezone.utc).isoformat()
                return appt
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found.")

    supabase = get_supabase_admin()
    res = supabase.table("appointments").update(updates).eq("id", appointment_id).execute()
    if not res.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found.")
    return res.data[0]
