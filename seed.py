from app.db import SessionLocal, engine, Base
from app.models import Tenant, User, AuditLog, TierEnum
from app.auth import pwd_context
from datetime import datetime

Base.metadata.create_all(bind=engine)

db = SessionLocal()

import hashlib

# Create tenants
tenant1 = Tenant(name="tenant1", tier=TierEnum.free, api_key_hash=hashlib.sha256("key1".encode()).hexdigest())
tenant2 = Tenant(name="tenant2", tier=TierEnum.pro, api_key_hash=hashlib.sha256("key2".encode()).hexdigest())

db.add(tenant1)
db.add(tenant2)
db.commit()

# Create users
user1 = User(username="owner1", email="owner1@tenant1.com", hashed_password=hashlib.sha256("pass".encode()).hexdigest(), role="owner", tenant_id=tenant1.id)
user2 = User(username="member1", email="member1@tenant1.com", hashed_password=hashlib.sha256("pass".encode()).hexdigest(), role="member", tenant_id=tenant1.id)
user3 = User(username="member2", email="member2@tenant1.com", hashed_password=hashlib.sha256("pass".encode()).hexdigest(), role="member", tenant_id=tenant1.id)

user4 = User(username="owner2", email="owner2@tenant2.com", hashed_password=hashlib.sha256("pass".encode()).hexdigest(), role="owner", tenant_id=tenant2.id)
user5 = User(username="member3", email="member3@tenant2.com", hashed_password=hashlib.sha256("pass".encode()).hexdigest(), role="member", tenant_id=tenant2.id)
user6 = User(username="member4", email="member4@tenant2.com", hashed_password=hashlib.sha256("pass".encode()).hexdigest(), role="member", tenant_id=tenant2.id)

db.add_all([user1, user2, user3, user4, user5, user6])
db.commit()

# Create audit logs with chain
logs = []
previous_hash = None
for i in range(10):
    content = f"{tenant1.id}-to{i}@example.com-subject{i}-{datetime.utcnow()}"
    current_hash = str(hash(content + (previous_hash or "")))
    log = AuditLog(
        tenant_id=tenant1.id,
        action="send_email",
        resource_type="email",
        details=f"To: to{i}@example.com, Subject: subject{i}",
        hash=current_hash,
        previous_hash=previous_hash
    )
    logs.append(log)
    previous_hash = current_hash

db.add_all(logs)
db.commit()

print("Seed data created")