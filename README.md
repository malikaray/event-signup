
# Event Signup System

A full-stack lead-capture platform for event managers. Guests scan a QR code, sign up in seconds on their phone, and the manager gets a searchable dashboard and one-click Excel export.

**Live Application:** https://event-signup-qte8.onrender.com

- [Try the signup form](https://event-signup-qte8.onrender.com/signup/1)
- [Admin dashboard](https://event-signup-qte8.onrender.com/admin)
- [Interactive API documentation](https://event-signup-qte8.onrender.com/docs)

*Demo data only. The first load may take about a minute while the free server wakes up. Admin access requires authentication.*

## The Problem

Paper sign-in sheets get lost, are hard to read, and take hours to type into a spreadsheet. This application collects contact details digitally and keeps track of which event each person attended.

## Features

- Per-event QR codes with unique registration links
- Responsive, mobile-friendly signup form
- Email and phone number validation
- Required consent checkbox
- Duplicate registration prevention
- Secure admin authentication
- Dashboard with registration statistics
- Search and event filtering
- Excel export with spreadsheet formula-injection protection
- Relational database supporting multiple events per attendee
- Automated testing and continuous integration

## Architecture

```mermaid
flowchart LR
    Guest([Guest]) -->|Scans| QR[Event QR Code]
    QR --> Form[Signup Page]
    Form -->|Registration| API[FastAPI Backend]
    Manager([Event Manager]) --> Dash[Admin Dashboard]
    Dash -->|JWT Authentication| API
    API --> DB[(PostgreSQL)]
    API --> XLSX[Excel Export]
    API --> QRGEN[QR Generator]
```

## Tech Stack

| Layer | Technologies |
|---|---|
| Backend | Python, FastAPI, Pydantic |
| Database | PostgreSQL, SQLite, SQLAlchemy |
| Authentication | JWT, bcrypt |
| Rate Limiting | SlowAPI |
| Frontend | HTML, CSS, JavaScript |
| QR Generation | qrcode |
| Excel Export | openpyxl |
| Testing | pytest |
| CI/CD | GitHub Actions |
| Containerization | Docker |
| Cloud Deployment | Render, Neon |

## Database Design

The application uses three related tables:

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
        date date
        string location
    }

    SIGNUPS {
        int id PK
        int attendee_id FK
        int event_id FK
        datetime created_at
    }
```

A unique constraint on attendee ID and event ID prevents duplicate registrations while allowing the same person to attend multiple events.

## API Overview

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| GET | `/signup/{event_id}` | Public | Registration page |
| POST | `/signup/{event_id}` | Public | Submit registration |
| GET | `/events/{event_id}/qr` | Public | Generate QR code |
| POST | `/login` | Public | Admin authentication |
| POST | `/events` | Admin | Create an event |
| GET | `/events` | Admin | List events |
| GET | `/admin/signups` | Admin | Search and filter registrations |
| GET | `/admin/stats` | Admin | Dashboard statistics |
| GET | `/export` | Admin | Download Excel report |

Interactive API documentation is available at `/docs`.

## Security

- bcrypt password hashing
- JWT authentication with 60-minute token expiration
- Environment variables for sensitive credentials
- Login rate limiting of 5 attempts per minute
- Registration rate limiting of 60 requests per minute
- Server-side input validation
- Protected administrative endpoints
- Safe DOM rendering using `textContent`
- Excel formula-injection protection
- HTTPS through Render

## Run Locally

### 1. Clone the repository

```bash
git clone https://github.com/malikaray/event-signup.git
cd event-signup
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

macOS or Linux:

```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env`.

Generate your own password hash and secret key:

```bash
python make_hash.py
```

Replace the corresponding placeholder values in `.env` with the generated credentials.

SQLite is used by default for local development.

### 5. Start the application

```bash
uvicorn app.main:app --reload
```

Open:

http://127.0.0.1:8000/admin

## Automated Testing

```bash
pytest -v
```

The project includes 19 automated tests covering:

- Authentication and authorization
- Event creation
- Registration and duplicate prevention
- Email and phone validation
- Consent validation
- QR code generation
- Excel export
- Formula-injection protection
- Search functionality
- Rate limiting

Tests run automatically through GitHub Actions on pushes to the main branch and pull requests.

## Docker Deployment

```bash
docker build -t event-signup .
docker run --rm -p 8000:8000 --env-file .env event-signup
```

The live application is deployed using Docker on Render, with a managed PostgreSQL database hosted on Neon.

## Project Limitations

- Free hosting may introduce startup delays.
- The public registration form is intended for demonstration using fictional data.
- The admin dashboard currently supports a single administrator.
- Rate limiting currently uses in-memory storage.

## Roadmap

- [ ] Unsubscribe and opt-out functionality
- [ ] Registration confirmation emails
- [ ] CSV import for existing contacts
- [ ] Registration analytics and charts
- [ ] Secure cookie-based authentication

## What I Learned

I learned how to connect a frontend, backend, and relational database to build a working full-stack application. One challenge I faced was preventing duplicate registrations while allowing the same person to attend different events. I also resolved a PostgreSQL driver issue during cloud deployment and learned how automated testing helps verify changes. In the future, I would improve authentication and add better registration analytics.

## Author

**Malika Ray**

Computer Science Student

[GitHub](https://github.com/malikaray)
