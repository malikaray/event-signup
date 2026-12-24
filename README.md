# EventFlow | Event Signup System

A full-stack event registration and lead-capture platform that replaces paper sign-in sheets with event-specific QR codes, mobile-friendly registration, attendee management, and formatted Excel reports.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Deployment-2496ED?logo=docker&logoColor=white)
[![Tests](https://github.com/malikaray/event-signup/actions/workflows/tests.yml/badge.svg)](https://github.com/malikaray/event-signup/actions/workflows/tests.yml)

## Explore the application

| Experience | Access |
|---|---|
| [EventFlow homepage](https://event-signup-qte8.onrender.com/) | Public |
| [Interactive demo dashboard](https://event-signup-qte8.onrender.com/demo) | No account required |
| [Event registration](https://event-signup-qte8.onrender.com/signup/1) | Public |
| [Admin dashboard](https://event-signup-qte8.onrender.com/admin) | Administrator credentials required |
| [Interactive API documentation](https://event-signup-qte8.onrender.com/docs) | Public documentation; admin operations require authentication |

**Demo data only.** Please use fictional contact details. The free hosting instance may take about a minute to wake up.

### Try the interactive demo

Click **Sign in as Demo Admin** to explore a preloaded fictional workspace. Create or edit an event, try a registration, view updated analytics, search and filter attendees, and download a real Excel workbook. Use **Reset sample data** to start again.

The interactive demo uses temporary browser state, not the production database or real admin credentials. Changes are isolated to the current page session, and are lost on reload or reset. Demo QR codes for preloaded events open a sample registration on another device; changes are not synchronized across devices. QR codes for newly created demo events open the demo entry page on another device.

## The problem

Paper registration sheets are easy to lose, hard to read, and slow to transfer into a spreadsheet. EventFlow provides a digital workflow where attendees can register from their phones and an event manager can organize registrations by event.

## Features

### Public registration
- Event-specific, scannable QR codes and registration links.
- Responsive registration page displaying the event name, date, and location.
- Email and phone format validation, consent requirement, and duplicate prevention.
- Registration confirmation and clear error messages.

### Admin workspace
- Authenticated dashboard with event totals, unique attendees, and registration counts.
- Registration analytics calculated from database records.
- Create and edit events; delete events only when they have no registrations.
- Search attendee names, email addresses, and phone numbers.
- Filter registrations by event and download formatted Excel reports.
- Responsive EventFlow interface with loading states, notifications, and confirmation dialogs.

### Engineering
- Normalized relational schema with foreign keys and unique constraints.
- JWT authentication, bcrypt password hashing, and rate limiting.
- Server-side input validation and plain-text rendering of user-provided information.
- 27 automated API tests and GitHub Actions continuous integration.
- Docker deployment with a managed PostgreSQL database.

## Architecture

```mermaid
flowchart LR
    Guest([Attendee]) -->|Scans| QR[Event QR code]
    QR --> Form[Registration page]
    Form -->|POST registration| API[FastAPI backend]
    Manager([Event manager]) --> Login[Admin login]
    Login --> Dash[Admin dashboard]
    Dash -->|JWT-authenticated requests| API
    API --> DB[(PostgreSQL)]
    API --> XLSX[Excel export]
    API --> QRGEN[QR generator]
    Recruiter([Demo visitor]) --> Demo[Interactive demo]
    Demo --> Browser[Temporary browser state]
    Demo --> DemoQR[Public demo QR endpoint]
    DemoQR --> QRGEN
```

The main application persists registrations in PostgreSQL. The public interactive demo is separate from the production database and does not issue admin authentication tokens.

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic |
| Frontend | HTML, CSS, vanilla JavaScript |
| Database | PostgreSQL, SQLite, SQLAlchemy |
| Authentication | JWT, bcrypt, python-dotenv |
| Rate limiting | SlowAPI |
| QR generation | qrcode, Pillow |
| Excel reports | openpyxl; browser-side XLSX generation in demo |
| Testing and CI | pytest, GitHub Actions |
| Containerization | Docker |
| Cloud deployment | Render, Neon |

## Database design

```mermaid
erDiagram
    ATTENDEES ||--o{ SIGNUPS : registers
    EVENTS ||--o{ SIGNUPS : contains
    ATTENDEES {
        int id PK
        string name
        string email UK
        string phone
        boolean consent
        datetime created_at
    }
    EVENTS {
        int id PK
        string name
        datetime date
        string location
    }
    SIGNUPS {
        int id PK
        int attendee_id FK
        int event_id FK
        datetime created_at
    }
```

The database stores each attendee separately from their registrations, so one attendee can register for multiple events without duplicating their contact record. A composite unique constraint on `(attendee_id, event_id)` prevents duplicate registrations for the same person and event.

## API overview

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| GET | `/` | Public | EventFlow homepage |
| GET | `/signup/{event_id}` | Public | Registration page |
| POST | `/signup/{event_id}` | Public, rate limited | Register an attendee |
| GET | `/events/{event_id}/details` | Public | Event information |
| GET | `/events/{event_id}/qr` | Public | Event QR image |
| POST | `/login` | Public, rate limited | Obtain an admin token |
| GET | `/admin` | Public login page | Admin interface |
| GET | `/events` | Admin | List events |
| POST | `/events` | Admin | Create events |
| PUT | `/events/{event_id}` | Admin | Edit an event |
| DELETE | `/events/{event_id}` | Admin | Delete an event with no registrations |
| GET | `/admin/signups` | Admin | Search and filter registrations |
| GET | `/admin/stats` | Admin | Retrieve analytics |
| GET | `/export` | Admin | Download an Excel report |
| GET | `/demo` | Public | Interactive fictional workspace |
| GET | `/demo/qr/{event_id}` | Public, rate limited | Demo QR image |

Interactive documentation is available at `/docs`.

## Security and privacy

- Passwords are stored as bcrypt hashes, not plaintext.
- JWT authentication tokens expire after 60 minutes.
- Administrative API endpoints require a valid token.
- Login requests are limited to 5 attempts per minute per IP; signup requests to 60 per minute per IP.
- Server-side validation checks email format, phone format, name, and consent.
- Dashboard user-generated content is rendered with `textContent` instead of inserting HTML.
- Spreadsheet exports treat user-provided strings as text to mitigate formula injection.
- Events with existing registrations cannot be deleted through the normal admin workflow.
- Secrets are loaded from environment variables and excluded from version control.
- The interactive demo uses fictional data and does not grant access to the production admin API.

These measures are part of the implementation, not a complete production security audit.

## Run locally

### 1. Clone the repository

```bash
git clone https://github.com/malikaray/event-signup.git
cd event-signup
python -m venv venv
```

### 2. Activate the environment

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env`, then run:

```bash
python make_hash.py
```

Choose a password and paste the generated `ADMIN_PASSWORD_HASH` and `SECRET_KEY` lines into your local `.env` file. Keep those values private. Use the default SQLite database for local development, or configure `DATABASE_URL` for PostgreSQL.

### 5. Run the application

```bash
python -m uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/`.

- Visit `/demo` to explore the sample workspace.
- Visit `/admin` to sign in with your configured credentials and create an event.
- Visit `/docs` to explore the API.

## Automated testing

```bash
python -m pytest -v
```

The current redesign passed all **27 tests locally**, covering:

- Authentication, authorization, and invalid tokens.
- Event creation, editing, and deletion restrictions.
- Registration, duplicate detection, and case-insensitive email handling.
- Consent, email, and phone validation.
- QR image generation and public event details.
- Excel export and formula-injection protection.
- Search, rate limiting, and public page availability.

The GitHub Actions workflow runs tests on pushes to `main` and pull requests. API tests use a temporary SQLite database; browser interactions and cloud deployment also require manual verification.

## Run with Docker

```bash
docker build -t event-signup .
docker run --rm -p 8000:8000 --env-file .env event-signup
```

The cloud deployment uses Render for the Docker web service and Neon for managed PostgreSQL. For durable data, configure a separate PostgreSQL database. Free hosting may introduce a startup delay after inactivity.

## Project structure

```text
event-signup/
├── app/
│   ├── auth.py
│   ├── database.py
│   ├── export.py
│   ├── main.py
│   ├── models.py
│   ├── qr.py
│   └── schemas.py
├── static/
│   ├── index.html
│   ├── admin.html
│   ├── signup.html
│   └── demo.html
├── tests/
│   ├── conftest.py
│   ├── test_api.py
│   └── test_redesign.py
├── .github/workflows/tests.yml
├── .env.example
├── Dockerfile
├── LICENSE
└── requirements.txt
```

## Limitations and roadmap

- The live application is a portfolio demonstration, not a production marketing service.
- The real admin workspace currently supports a single administrator.
- Rate limiting uses in-memory storage; the demo does not persist changes or synchronize across devices.
- [ ] Add unsubscribe and consent-management functionality.
- [ ] Add registration confirmation emails.
- [ ] Support importing existing contacts from CSV.
- [ ] Add registration trends over time.
- [ ] Improve authentication session handling with secure cookies.
- [ ] Add database migrations with Alembic.

## What I learned

This project helped me understand how a frontend, API, and relational database work together. During testing, I encountered a duplicate-email bug caused by inconsistent capitalization and fixed it by normalizing email addresses. I also worked through a PostgreSQL driver compatibility issue during deployment. I used AI-assisted development to learn and iterate on the application, including its redesigned interface and automated tests.

## Author

**Malika Ray** — Computer Science student, University of North Texas

[GitHub](https://github.com/malikaray) · [Project repository](https://github.com/malikaray/event-signup)

## License

MIT — see [LICENSE](LICENSE).
