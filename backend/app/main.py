from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.routers import (
    analytics,
    appointments,
    chat,
    customers,
    followups,
    health,
    leads,
    settings as settings_router,
    staff,
    visitors,
)

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.2.0",
    description="AI-powered virtual sales assistant and CRM backend for software companies.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(visitors.router)
app.include_router(customers.router)
app.include_router(leads.router)
app.include_router(chat.router)
app.include_router(appointments.router)
app.include_router(followups.router)
app.include_router(analytics.router)
app.include_router(settings_router.router)
app.include_router(staff.router)
