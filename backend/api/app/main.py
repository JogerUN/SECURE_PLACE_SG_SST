from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.core.config import settings
from app.core.database import engine
from app.core.protection import ProtectionError, load_keyring
from app.core.request_limits import RequestLimits
from app.domains.dashboard import routes as dashboard
from app.domains.employees import routes as employees
from app.domains.identity import sessions as auth
from app.domains.identity import users
from app.domains.meetings import minutes, recordings
from app.domains.meetings import official_routes as official_minutes
from app.domains.meetings import routes as meetings
from app.domains.notifications import routes as notifications
from app.domains.reports import routes as reports
from app.domains.trainings import routes as trainings


@asynccontextmanager
async def lifespan(app):
    load_keyring()
    if settings.CHECK_RUNTIME_ROLE:
        with engine.connect() as conn:
            ready = conn.scalar(
                text("""
                select version_num = '20261209_0017' and not exists (
                    select from pg_roles where rolname = current_user
                    and (rolsuper or rolcreaterole or rolcreatedb or rolreplication or rolbypassrls))
                    and not has_table_privilege(current_user, 'audit_events', 'TRUNCATE,DELETE,UPDATE')
                    and not pg_has_role(current_user, (select relowner from pg_class
                        where oid='official_minutes'::regclass), 'USAGE')
                    from alembic_version
            """)
            )
            if not ready:
                raise RuntimeError("Revisar esquema y permisos de la cuenta de ejecución")
    yield


app = FastAPI(title="Secure Place SG-SST API", version="0.3.0", lifespan=lifespan)
app.add_middleware(RequestLimits)


@app.exception_handler(RequestValidationError)
async def invalid_input(request: Request, exc: RequestValidationError):
    # Validation errors can otherwise echo an entire password or medical payload.
    return JSONResponse(
        {"detail": [{"loc": e["loc"], "type": e["type"]} for e in exc.errors()]}, status_code=422
    )


@app.exception_handler(ProtectionError)
async def invalid_private_content(request: Request, exc: ProtectionError):
    return JSONResponse({"detail": "No se pudo verificar el contenido privado"}, status_code=409)


for router in (
    auth.router,
    users.router,
    employees.router,
    minutes.router,
    recordings.router,
    meetings.router,
    official_minutes.router,
    trainings.router,
    reports.router,
    dashboard.router,
    notifications.router,
):
    app.include_router(router, prefix="/api/v1")


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "healthy", "service": "secure-place-api"}
