from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.routers import auth, profile, gig, admin, bid, contract, payment
from app.core.dependencies import get_current_user, require_roles
from app.models.user import User


app = FastAPI(
    title="GigWiser API",
    description="Backend API for the Student Gig and Freelance Marketplace",
    version="1.0.0"
)


# Register API routers
app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(gig.router)
app.include_router(admin.router)
app.include_router(bid.router)
app.include_router(contract.router)
app.include_router(payment.router)

# Allow the Nuxt frontend to communicate with the backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "message": "Welcome to GigWiser API!",
        "status": "running"
    }


@app.get("/health/database")
def database_health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))

        return {
            "database": "connected",
            "message": "Successfully connected to Supabase PostgreSQL!"
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed."
        )


@app.get("/api/auth/me")
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return {
        "id": current_user.id,
        "full_name": current_user.full_name,
        "email": current_user.email,
        "role": current_user.role
    }


@app.get("/api/admin/dashboard")
def admin_dashboard(
    current_user: User = Depends(require_roles("admin"))
):
    return {
        "message": "Welcome to the Admin Dashboard!",
        "admin": current_user.full_name,
        "role": current_user.role
    }