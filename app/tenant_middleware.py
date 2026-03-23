from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from sqlalchemy.orm import Session
from app.db import SessionLocal
from app.auth import get_tenant_by_api_key

class TenantMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        api_key = request.headers.get("X-API-Key")
        if api_key:
            db: Session = SessionLocal()
            try:
                tenant = get_tenant_by_api_key(db, api_key)
                if tenant:
                    request.state.tenant = tenant
            finally:
                db.close()
        response = await call_next(request)
        return response