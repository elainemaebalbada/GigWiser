from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.core.limiter import limiter
from app.routers import (
    auth,
    profile,
    gig,
    admin,
    bid,
    contract,
    contract_thread,
    payment,
    location,
    payout,
    notification,
)

from app.routers.xendit_webhook import (
    router as xendit_webhook_router,
)


app = FastAPI(
    title="GigWiser API",
    description="Backend API for the Student Gig and Freelance Marketplace",
    version="1.0.0",
)


# RATE LIMITING CONFIGURATION
app.state.limiter = limiter
app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler,
)


# REGISTER API ROUTERS
app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(gig.router)
app.include_router(admin.router)
app.include_router(payout.router)
app.include_router(payout.freelancer_router)
app.include_router(bid.router)
app.include_router(contract.router)
app.include_router(contract_thread.router)
app.include_router(payment.router)
app.include_router(location.router)
app.include_router(xendit_webhook_router)
app.include_router(notification.router)

# CORS CONFIGURATION
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
        "https://reading-connecticut-strength-determination.trycloudflare.com",
        "https://gigwiser.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# HOME
@app.get("/")
def home():
    return {
        "message": "Welcome to GigWiser API!",
        "status": "running",
    }


# DATABASE HEALTH CHECK
@app.get("/health/database")
def database_health(
    db: Session = Depends(get_db),
):
    try:
        db.execute(text("SELECT 1"))

        return {
            "database": "connected",
            "message": "Successfully connected to Supabase PostgreSQL!",
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed.",
        )