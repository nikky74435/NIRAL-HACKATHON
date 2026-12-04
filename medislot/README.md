# MediSlot — Hospital Appointment Booking Platform

> ⚠️ **DEMO APPLICATION**: All hospitals, doctors and data are fictional. For demonstration only.

## Overview

MediSlot is a full-stack hospital appointment booking platform built with:

- **Backend**: Python 3.12 + Flask + SQLAlchemy
- **Database**: SQLite (dev) / PostgreSQL (prod)
- **Frontend**: HTML5 + CSS3 + Vanilla JavaScript
- **Authentication**: Flask-Login + bcrypt

## Quick Start

```bash
# 1. Navigate to project
cd c:\Project\medislot

# 2. Install dependencies (if not already done)
pip install flask flask-sqlalchemy flask-login flask-jwt-extended flask-bcrypt flask-cors flask-mail python-dotenv Pillow

# 3. Copy and configure environment
copy .env.example .env
# Generate a unique session-signing key and set SECRET_KEY in .env:
python -c "import secrets; print(secrets.token_urlsafe(48))"

# 4. Run the application
python app.py
```

The app starts at **http://localhost:5000**

## Deploying on Vercel

The Git repository keeps the Flask project in the `medislot/` directory.
The repository-root `app.py` exposes that Flask application to Vercel, and
the repository-root `requirements.txt` lists its runtime dependencies. In
Vercel Project Settings, set **Root Directory** to `.` (the repository root)
and use the Python framework preset.

Set these environment variables in Vercel before deploying:

- `SECRET_KEY`: a strong, unique random value.
- `MEDISLOT_ENV`: `production`.
- `DATABASE_URL`: a persistent PostgreSQL database URL for production data.

Do not use the development SQLite database for production; Vercel function
storage is not persistent.

## Demo Accounts

| Role | Email | Password |
|------|-------|----------|
| Super Admin | superadmin@medislot.demo | Admin@123 |
| Patient 1 | patient1@medislot.demo | Patient@123 |
| Patient 2 | patient2@medislot.demo | Patient@123 |
| Doctor | dr.rajesh.sharma@demo.com | Doctor@123 |
| Hospital Admin | admin.hospital1@medislot.demo | HAdmin@123 |

## Key Pages

| URL | Description |
|-----|-------------|
| `/` | Landing page |
| `/find-hospitals` | Hospital search |
| `/find-doctors` | Doctor search |
| `/specialities` | Medical specialities |
| `/book?doctor_id=1` | Book appointment |
| `/patient/dashboard` | Patient dashboard |
| `/doctor/dashboard` | Doctor portal |
| `/admin/dashboard` | Hospital admin |
| `/superadmin/dashboard` | Super admin |
| `/login` | Login |
| `/register` | Register |

## Anti-Double-Booking

The slot engine uses:
1. Database-level `UniqueConstraint` on (doctor_id, hospital_id, slot_date, start_time)
2. `SELECT ... FOR UPDATE` row-level locking during reservation
3. 10-minute slot reservation hold during checkout
4. Lazy release of expired reservations during availability checks, plus periodic cleanup
5. Status: AVAILABLE → RESERVED → BOOKED

## Expired Reservation Cleanup

Expired holds are also cleaned up by a Flask CLI command. Run it from the
project directory:

```powershell
python -m flask --app app cleanup-expired-reservations
```

To run it automatically on Windows, create a Task Scheduler task with a trigger
that repeats every minute indefinitely. Set:

- **Program/script:** `python`
- **Add arguments:** `-m flask --app app cleanup-expired-reservations`
- **Start in:** `C:\Project\medislot` (or the directory containing `app.py`)

The command uses bounded batches and can be safely run repeatedly. It only
removes expired, unconverted reservation records; it leaves converted
reservations and reservations linked to active appointments untouched. It never
deletes appointment or slot records. Availability checks continue to perform
lazy cleanup as before.

## Razorpay Integration

Leave `RAZORPAY_KEY_ID` and `RAZORPAY_KEY_SECRET` empty in `.env` to use development mode (simulated payments).

To activate real payments:
1. Create account at https://razorpay.com
2. Get API keys from Dashboard → Settings → API Keys
3. Set keys in `.env`

## Project Structure

```
medislot/
├── app.py              # Flask application entry point
├── seed.py             # Demo data seeder
├── .env.example        # Environment template
├── backend/
│   ├── models/         # SQLAlchemy database models
│   ├── routes/         # API route blueprints
│   └── utils/          # Helpers, slot engine, auth
└── frontend/
    ├── templates/      # Jinja2 HTML templates
    └── static/         # CSS, JS, images
```

## Database

SQLite database created automatically at `medislot.db` on first run.

For databases created before the booking-integrity indexes were added, apply
`migrations/20261203_booking_integrity.sql` once before restarting the app. The
migration adds a unique active appointment per slot (cancelled history is
preserved) and unique daily queue numbers per doctor and hospital.

For PostgreSQL, set:
```
DATABASE_URL=postgresql://user:password@localhost:5432/medislot
```

## Security Notes

- Passwords hashed with bcrypt
- Role-based access control on all dashboard routes
- CSRF protection via Flask session signing and a per-session token
- Configure a unique `SECRET_KEY` and trusted `CORS_ALLOWED_ORIGINS` before running
- SQLite connections enable foreign-key checks; medical files are served only to authorized users
- Input validation on all API endpoints
- Audit logs for key actions
- Never store card details directly
