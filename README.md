# Multi-Tenant Email API

A FastAPI-based multi-tenant email sending API with rate limiting, audit trails, and job queuing.

## Local Setup

1. Install dependencies: `pip install -r requirements.txt`
2. Run with Docker: `docker-compose up --build`
3. Seed data: `python seed.py`

## Architectural Decisions

- **Framework**: FastAPI for async API with auto-docs.
- **Database**: PostgreSQL with SQLAlchemy ORM for multi-tenant isolation at query level.
- **Cache/Queue**: Redis for rate limiting (sliding window) and job queuing.
- **Authentication**: API key for tenant auth, JWT for user auth.
- **Rate Limiting**: Sliding window per tenant based on tier (free: 10/min, pro: 100/min, enterprise: 1000/min).
- **Audit Trail**: Chain hashing for tamper detection.
- **Queue**: Redis list for email jobs with retry logic (simulated).

## Sliding Window Rate Limiter Implementation

Uses Redis sorted sets to track request timestamps. Removes old entries outside the 60-second window, counts current requests, and blocks if over limit.

## Audit Chain Mechanism

Each audit entry includes a hash of its content plus the previous entry's hash. Verification checks the chain integrity.

## Known Limitations

- No actual email sending (queued but not processed).
- Simple hash (not cryptographic).
- No cursor pagination implemented.
- Metrics are placeholders.

## Hardest Problem Solved

Implementing tenant isolation at the query level without middleware leaks.

## Tenant Isolation

All queries include `tenant_id` filter from the authenticated tenant.

## One Thing I'd Do Differently

Use a proper job queue like Celery instead of Redis list.