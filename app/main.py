from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from app.db import engine, Base, get_db
from app.models import Tenant, User, AuditLog
from app.auth import router as auth_router
from app.tenant_middleware import TenantMiddleware
from app.rate_limiter import RateLimiterMiddleware
import redis
import os
import time
from datetime import datetime, timedelta

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Multi-Tenant Email API", version="1.0.0")

# Add middlewares
app.add_middleware(TenantMiddleware)
app.add_middleware(RateLimiterMiddleware)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router, prefix="/auth", tags=["auth"])

INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY", "internal-key")

def verify_internal_key(api_key: str = None):
    if api_key != INTERNAL_API_KEY:
        raise HTTPException(status_code=403, detail="Invalid internal API key")

@app.get("/")
def read_root():
    return {"message": "Welcome to the Multi-Tenant Email API"}

@app.post("/emails")
def send_email(to: str, subject: str, body: str, tenant=Depends(lambda: None), db: Session = Depends(get_db)):
    if not tenant:
        raise HTTPException(status_code=401, detail="Tenant required")
    
    # Get last audit hash
    last_audit = db.query(AuditLog).filter(AuditLog.tenant_id == tenant.id).order_by(AuditLog.id.desc()).first()
    previous_hash = last_audit.hash if last_audit else None
    
    # Create audit entry
    content = f"{tenant.id}-{to}-{subject}-{datetime.utcnow()}"
    current_hash = str(hash(content + (previous_hash or "")))
    
    audit_entry = AuditLog(
        tenant_id=tenant.id,
        action="send_email",
        resource_type="email",
        details=f"To: {to}, Subject: {subject}",
        hash=current_hash,
        previous_hash=previous_hash
    )
    db.add(audit_entry)
    db.commit()
    
    # Queue email job
    redis_client = redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379"))
    job = {"to": to, "subject": subject, "body": body, "tenant_id": tenant.id}
    redis_client.lpush("email_queue", str(job))
    
    return {"message": "Email queued"}

@app.get("/health")
def health_check(internal_key: str = None):
    verify_internal_key(internal_key)
    # Check db
    try:
        db = SessionLocal()
        db.execute("SELECT 1")
        db.close()
        db_status = "ok"
    except:
        db_status = "error"
    
    # Check redis
    try:
        redis_client = redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379"))
        redis_client.ping()
        redis_status = "ok"
    except:
        redis_status = "error"
    
    # Queue depth
    try:
        queue_depth = redis_client.llen("email_queue")
    except:
        queue_depth = 0
    
    return {
        "api": "ok",
        "database": db_status,
        "redis": redis_status,
        "queue_depth": queue_depth,
        "avg_response_time": 0.1  # Placeholder
    }

@app.get("/metrics")
def get_metrics(internal_key: str = None, db: Session = Depends(get_db)):
    verify_internal_key(internal_key)
    # Per tenant metrics
    tenants = db.query(Tenant).all()
    metrics = {}
    for tenant in tenants:
        audit_count = db.query(AuditLog).filter(AuditLog.tenant_id == tenant.id).count()
        # Placeholder for other metrics
        metrics[tenant.name] = {
            "total_requests": audit_count,
            "rate_limit_breaches": 0,  # Placeholder
            "email_delivery_rate": 1.0  # Placeholder
        }
    return metrics

@app.get("/audit/verify")
def verify_audit_chain(tenant=Depends(lambda: None), db: Session = Depends(get_db)):
    if not tenant:
        raise HTTPException(status_code=401, detail="Tenant required")
    
    logs = db.query(AuditLog).filter(AuditLog.tenant_id == tenant.id).order_by(AuditLog.id).all()
    intact = True
    broken_at = None
    for i, log in enumerate(logs):
        content = f"{log.tenant_id}-{log.details.split(',')[0].split(': ')[1]}-{log.details.split(',')[1].split(': ')[1]}-{log.timestamp}"
        expected_hash = str(hash(content + (log.previous_hash or "")))
        if log.hash != expected_hash:
            intact = False
            broken_at = log.id
            break
    return {"intact": intact, "broken_at": broken_at}