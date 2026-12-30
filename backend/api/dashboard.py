from pathlib import Path

from fastapi.staticfiles import StaticFiles

from backend.api.main import app
from backend.api.analytics import router as analytics_router
from backend.api.monitoring import router as monitoring_router
from backend.api.reachability import router as reachability_router


PROJECT_ROOT = Path(__file__).resolve().parents[2]

FRONTEND_DIR = PROJECT_ROOT / "frontend" / "dist"

app.include_router(analytics_router)
app.include_router(monitoring_router)
from backend.api.security import router as security_router

app.include_router(reachability_router)
from backend.api.assistant import router as assistant_router

app.include_router(security_router)
from backend.api.voice import router as voice_router

app.include_router(assistant_router)
from backend.api.notifications import router as notifications_router

app.include_router(voice_router)
from backend.api.remediation import router as remediation_router

app.include_router(notifications_router)
from backend.api.syslog import router as syslog_router

app.include_router(remediation_router)
app.include_router(syslog_router)

from backend.api.snmp_traps import router as snmp_traps_router
app.include_router(snmp_traps_router)

from backend.api.config_drift import router as config_drift_router
app.include_router(config_drift_router)

app.mount(
    "/",
    StaticFiles(directory=FRONTEND_DIR, html=True),
    name="dashboard"
)