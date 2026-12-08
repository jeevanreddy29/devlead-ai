from collections import Counter
from typing import Any
from fastapi import APIRouter, Depends

from app.core.auth import StaffUser, get_current_staff
from app.core.config import Settings, get_settings
from app.core.demo_store import demo_store
from app.core.supabase_client import get_supabase_admin

router = APIRouter(prefix="/api/v1/analytics", tags=["analytics"])


@router.get("/summary")
def get_analytics_summary(
    _: StaffUser = Depends(get_current_staff),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    if settings.demo_mode and not settings.has_supabase:
        leads = demo_store.leads
        appointments = demo_store.appointments
        activities = sorted(demo_store.activities, key=lambda a: a["created_at"], reverse=True)[:10]
    else:
        supabase = get_supabase_admin()
        leads = supabase.table("leads").select("*").execute().data
        appointments = supabase.table("appointments").select("*").execute().data
        activities = (
            supabase.table("activities")
            .select("*")
            .order("created_at", desc=True)
            .limit(10)
            .execute()
            .data
        )

    total_leads = len(leads)
    temp_counts = Counter(l.get("temperature", "cold") for l in leads)
    service_counts = Counter(l.get("service_type", "unknown") for l in leads)
    status_counts = Counter(l.get("status", "new") for l in leads)
    scheduled_appts = sum(1 for a in appointments if a.get("status") == "scheduled")
    avg_score = round(sum(l.get("lead_score", 0) for l in leads) / total_leads, 1) if total_leads else 0.0
    conversion_rate = round((scheduled_appts / total_leads) * 100, 1) if total_leads else 0.0

    return {
        "total_leads": total_leads,
        "hot_leads": temp_counts.get("hot", 0),
        "warm_leads": temp_counts.get("warm", 0),
        "cold_leads": temp_counts.get("cold", 0),
        "scheduled_appointments": scheduled_appts,
        "average_lead_score": avg_score,
        "booking_conversion_rate": conversion_rate,
        "by_service": dict(service_counts),
        "by_status": dict(status_counts),
        "recent_activities": activities,
    }
