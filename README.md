# GigWiser: A Student Gig and Freelance Marketplace

**Find Gigs. Share Skills. Work Smarter.**

## Project Description

GigWiser is a student-focused gig and freelance marketplace designed to connect students who offer skills and freelance services with individuals or organizations that need specific tasks completed.

The platform provides a centralized environment where clients can post gig opportunities, freelancers can submit proposals, and both parties can manage their agreements and project transactions.

GigWiser aims to support student freelancing by providing an organized process for discovering opportunities, selecting freelancers, managing contracts, and monitoring payments.

## Project Objectives

1. To provide a platform where clients can publish gig opportunities and students can find freelance work.
2. To allow freelancers to submit bids and proposals for available gigs.
3. To provide a structured process for selecting freelancers and managing contracts.
4. To support secure payment processing and an escrow-based payment workflow.
5. To provide administrative tools for managing gig approvals and platform transactions.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | Nuxt 3, Vue 3, TypeScript |
| Styling | Tailwind CSS |
| Backend | Python, FastAPI |
| Database | PostgreSQL (Supabase) |
| ORM | SQLAlchemy |
| Database Migrations | Alembic |
| Authentication | JWT |
| Password Hashing | Argon2 |
| API Documentation | FastAPI / Swagger UI |

## User Roles

- **Client** – Posts gig opportunities, reviews freelancer proposals, selects freelancers, and manages contracts and payments.
- **Freelancer** – Browses available gigs, submits bids, and manages accepted contracts.
- **Administrator** – Reviews and approves gig listings and manages administrative operations.

## Core System Modules

1. **Authentication and User Management** – User registration, login, password hashing, and role-based access control.
2. **Profiles and Portfolio** – User profile information and profile management.
3. **Gig Requests** – Creation, viewing, and administrative approval of gig listings.
4. **Bidding** – Submission of proposals and client decisions on freelancer bids.
5. **Contracts** – Creation and management of agreements based on accepted bids.
6. **Payments and Escrow** – Payment record management and preparation for payment gateway integration.
7. **Gig Ticket Thread** – Contract-related communication and project updates.
8. **Payouts** – Administrative recording and management of freelancer payouts.

## Development Progress

**Backend Development**

The backend has been established using FastAPI and connected to a PostgreSQL database hosted on Supabase.

The following modules have been implemented and tested:

- User registration and login
- JWT authentication and role-based access control
- User profile creation and updating
- Gig creation, listing, and administrative approval
- Freelancer bid submission and client bid decisions
- Contract creation from accepted bids
- Initial payment and escrow record management

SQLAlchemy models and Alembic database migrations have also been established for the implemented database tables.

**Frontend Development**

The frontend has been initialized using Nuxt 3 and Vue 3 with TypeScript. The initial project structure, configuration, dependencies, and starting page have been established.

Further interface development and integration with the backend APIs are still in progress.

**Third-Party Integrations**

PayMongo Sandbox integration is planned for client prepayments. Access to the Sandbox environment is currently being addressed.

Other planned integrations and supporting services will be implemented as development progresses.

## Current Development Status

As of November 19, 2026, GigWiser is in the backend development and initial frontend setup phase.

| Area | Current Status |
|---|---|
| Backend framework setup | Completed |
| Database connection | Completed |
| Authentication and authorization | Implemented and tested |
| Profiles | Implemented and tested |
| Gig Requests | Implemented and tested |
| Bidding | Implemented and tested |
| Contracts | Basic implementation completed and tested |
| Payment records | Initial implementation completed and tested |
| Nuxt frontend setup | Completed |
| Frontend interface development | In progress |
| Frontend-backend integration | Pending |
| PayMongo Sandbox integration | Pending |
| Gig Ticket Thread | Pending |
| Payout management | Pending |

## Project Scope

GigWiser is intended to support the gig lifecycle, from posting opportunities and selecting freelancers to managing contracts, payments, and project completion.

The proposed escrow workflow will use PayMongo Sandbox for client prepayments. Freelancer payouts will be managed and recorded by the administrator rather than automatically transferred through the payment gateway.

The platform is being developed as an academic project and will initially focus on its core marketplace functionality.

## Repository Structure

```text
GigWiser/
├── backend/
│   ├── app/
│   │   ├── core/
│   │   ├── database/
│   │   ├── models/
│   │   ├── routers/
│   │   ├── schemas/
│   │   └── services/
│   ├── migrations/
│   ├── alembic.ini
│   ├── main.py
│   └── requirements.txt
│
├── frontend/
│   ├── pages/
│   ├── public/
│   ├── server/
│   ├── app.vue
│   ├── nuxt.config.ts
│   └── package.json
│
└── .gitignore
```

## Running the Project Locally

### Backend

1. Navigate to the backend directory.
2. Create and activate a Python virtual environment.
3. Install the required dependencies.
4. Configure the required environment variables in a local `.env` file.
5. Start the FastAPI development server.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8002
```

API documentation:

`http://127.0.0.1:8002/docs`

### Frontend

1. Navigate to the frontend directory.
2. Install the dependencies.
3. Start the Nuxt development server.

```powershell
cd frontend
npm install
npm run dev
```

## Development Team

**Project:** GigWiser: A Student Gig and Freelance Marketplace

**Course:** IT 109 – System Integration and Architecture

**Repository:** [GigWiser on GitHub](https://github.com/elainemaebalbada/GigWiser)

---

*This project is currently under development. Features and integrations may be updated as development progresses.*
