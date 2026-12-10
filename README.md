# GigWiser | Student Gig & Skill Marketplace

GigWiser connects student freelancers with clients on and off campus and tracks each gig from posting through payout. It supports work such as graphic design, proofreading, tutoring, and web development. GigWiser is **Hello World Forward**’s **IT 109 – System Integration and Architecture** final project for **Project Idea 2 — Student Gig & Skill Marketplace**.

[Shared GitHub repository](https://github.com/elainemaebalbada/GigWiser)

## Team Hello World Forward

| Member | Role | Contribution |
| --- | --- | --- |
| Elaine Mae M. Balbada | Full-Stack Developer | Developed frontend and backend features and connected the interface to the API. |
| Richelle Ann W. Calabroso | Frontend Developer | Developed frontend pages and the user interface. |
| Yvvohne T. Campos | Documentation | Helped write and organize the system documentation. |
| Chrizza Patricia Mandap | Documentation | Helped prepare and review the system documentation. |

## Roles and core features

| Role | Main actions |
| --- | --- |
| Client | Create, view, edit, and cancel gig requests. Review and select bids, fund contracts, and approve submitted work. |
| Freelancer (student) | Manage a profile and portfolio, browse approved gigs, create and edit bids, withdraw bids, submit final deliverable links, confirm GCash payout details per contract, and track payouts. |
| Administrator | Approve or reject gig listings, monitor contracts and escrow records, mark approved contracts ready for payout, review confirmed GCash details, and record manual transfers with a reference. |

- **Profiles and portfolios** let freelancers showcase skills, set their location using the PSGC API, and manage work samples.
- **Gig requests and bids** let clients post work and compare proposals. Administrators approve or reject requests, and freelancers can track bids after funded gigs leave the public listings.
- **Xendit checkout and contract funding** let the client fund a gig after selecting a freelancer’s bid. Once GigWiser verifies the payment through Xendit, it creates a funded contract and a shared ticket thread that both parties can access.
- **Contract tickets and deliverables** let clients and freelancers post updates, edit or delete their own messages, and share links or attachments. The freelancer submits a final deliverable link, and the client reviews and approves the work.
- **In-app and email notifications** inform users about relevant activity. Administrators receive an in-app alert for new gig requests. GigWiser sends transactional emails through Gmail SMTP for events such as new bids, confirmed funding, deliverable submissions, approvals, and payout updates.
- **Manual GCash payouts** let freelancers confirm a receiving account for each contract. The administrator sends the transfer through GCash and records the reference in GigWiser.

**Contract lifecycle** — Funded → Submitted → Approved → Ready for Payout → Paid Out.

## Stack and integrations

| Component | Current implementation |
| --- | --- |
| Frontend | Nuxt 3, Vue 3, TypeScript, Tailwind CSS, and shadcn-vue |
| API and database | Python FastAPI REST API, SQLAlchemy, Alembic, and one Supabase PostgreSQL database |
| Google OAuth 2.0 | Sign in with Google and create or link an account. New users select an eligible role. |
| PSGC Address API | Cascading Region → Province → City/Municipality → Barangay selection for profiles, with codes and names stored together. |
| Gmail SMTP | Transactional email for milestones such as bids, funding, submission, approval, and payout. |
| Supabase Storage | Profile photos, portfolio files, and private ticket attachments. PostgreSQL stores URLs or object keys. |
| In-memory cache | Approved gig listings and bid counts have a 30-second TTL. PSGC responses have a 24-hour TTL. Relevant approval, bid, and payment operations invalidate the listing cache. The cache is local to each API process. |
| Xendit test mode | Hosted PHP Payment Sessions. The backend checks the webhook token and verifies provider session details before applying payment and contract updates. |
| Cloudflare Turnstile | Backend verification of CAPTCHA tokens on public authentication forms. |

**Xendit Test Mode** is the instructor-approved provider for client prepayments. Administrators send freelancer payouts manually through GCash and record the transfer reference in GigWiser.

## Local setup

Use Python 3.12 and Node.js 24 with npm. Set up a free-tier Supabase project and PostgreSQL connection, Google OAuth web client, Gmail SMTP App Password, Turnstile site and secret keys, and Xendit test credentials for a full integration demo. The course requires free tiers or test modes and prohibits entering credit card details. Use test credentials for checkout.

### 1. Configure the API

Create `backend/.env` with the following placeholders. Database URL, JWT secret, and Google client ID are required by the settings loader. Configure the remaining service groups to exercise those features. Keep backend credentials out of Git and the frontend.

```dotenv
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:PORT/DATABASE?sslmode=require
JWT_SECRET_KEY=replace_with_a_long_random_secret
GOOGLE_CLIENT_ID=replace_with_google_oauth_web_client_id
FRONTEND_BASE_URL=http://localhost:3000
TURNSTILE_SECRET_KEY=replace_with_turnstile_secret_key

SUPABASE_URL=https://PROJECT_REF.supabase.co
SUPABASE_SERVICE_ROLE_KEY=replace_with_supabase_service_role_key
SUPABASE_PROFILE_BUCKET=profile-pictures
SUPABASE_PORTFOLIO_BUCKET=portfolio-files
SUPABASE_CONTRACT_ATTACHMENTS_BUCKET=contract-attachments

SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your_account@gmail.com
SMTP_PASSWORD=replace_with_gmail_app_password
SMTP_FROM_EMAIL=your_account@gmail.com
SMTP_FROM_NAME=GigWiser
SMTP_USE_TLS=true

XENDIT_SECRET_KEY=replace_with_xendit_test_secret_key
XENDIT_CALLBACK_TOKEN=replace_with_xendit_callback_token
XENDIT_API_URL=https://api.xendit.co
XENDIT_SUCCESS_RETURN_URL=https://YOUR_FRONTEND_HOST/payment/success
XENDIT_CANCEL_RETURN_URL=https://YOUR_FRONTEND_HOST/payment/cancel
```

Use the connection details from Supabase and URL-encode special characters in the database password. Create public buckets for `profile-pictures` and `portfolio-files` and a private bucket for `contract-attachments`. Optional JWT overrides are `JWT_ALGORITHM` (default `HS256`) and `ACCESS_TOKEN_EXPIRE_MINUTES` (default `30`).

From the repository root in PowerShell:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe create_admin.py
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8000
```

Run migrations against a reachable PostgreSQL database. The current Alembic head is `ae8d571c3f42`, which adds per-contract GCash confirmation fields. Check it with `.\.venv\Scripts\python.exe -m alembic current`. The workflow migration queries the database during upgrade and requires an online connection.

On macOS or Linux, use `.venv/bin/python` for the same commands. Run the interactive admin script once per intended admin account. Check [Swagger UI](http://127.0.0.1:8000/docs) and the [database health endpoint](http://127.0.0.1:8000/health/database).

### 2. Configure and start Nuxt

Create `frontend/.env`. Set the API base explicitly because the source default points to a development tunnel. The Google client ID must match the backend setting.

```dotenv
NUXT_PUBLIC_API_BASE=http://127.0.0.1:8000
NUXT_PUBLIC_GOOGLE_CLIENT_ID=replace_with_google_oauth_web_client_id
NUXT_PUBLIC_TURNSTILE_SITE_KEY=replace_with_turnstile_site_key
```

From the repository root in a second terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). Register the frontend origin with Google OAuth and configure the corresponding hostname in Turnstile.

### 3. Connect Xendit test checkout

1. Expose FastAPI on a public HTTPS URL. For a local demo, run `ngrok http 8000` in a separate terminal.
2. In Xendit Test Mode, configure `payment_session.completed` and `payment_session.expired` to reach `https://YOUR_API_HOST/api/webhooks/xendit`. Set `XENDIT_CALLBACK_TOKEN` to the token Xendit sends in `x-callback-token`.
3. Set the success and cancel URLs to the corresponding pages on a reachable HTTPS frontend. For a local Nuxt demo, use an HTTPS frontend tunnel such as `cloudflared tunnel --url http://localhost:3000`.
4. When opening the frontend through its public URL, set `NUXT_PUBLIC_API_BASE` to the public API URL. Set `FRONTEND_BASE_URL` to the frontend address used for app links, allow that frontend origin in the CORS list in `backend/main.py`, and add the frontend hostname to the dev server’s allowed hosts in `frontend/nuxt.config.ts` if needed. Restart the affected process after configuration changes.
5. Use the Xendit test environment and keep both tunnels running during checkout. The return page can show the result, while the backend verifies payment against Xendit before updating records.

### 4. Run the available checks

Run backend tests from `backend/` after configuring the API settings:

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
.\.venv\Scripts\python.exe -m pytest tests -q
```

Run `npm run build` from `frontend/` to check the production build. The API tests cover CRUD and payment processing with isolated fixtures.
