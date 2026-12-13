# Eventora — Event Ticket Booking System

Eventora is an event discovery and ticket booking application for the Incubyte Software Craftsperson Apprenticeship assessment. Customers can register, search upcoming events, reserve tickets and cancel eligible bookings. Administrators can create and edit events, add seats and delete events that have no booking history.

![Eventora discovery page showing upcoming events and ticket availability](screenshots/event-discovery.png)

**Application walkthrough:** [Login](screenshots/login.png) · [Book tickets](screenshots/booking-dialog.png) · [My Bookings](screenshots/my-bookings.png) · [Admin dashboard](screenshots/admin-dashboard.png) · [Mobile discovery](screenshots/mobile-discovery.png)

## Run locally

Use two PowerShell terminals starting in the repository root. The verified environment used Windows, Python 3.11, Node.js 24 and npm 11. Dependency installation requires registry access or a populated package cache.

### 1. Install and start the backend

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not $env:JWT_SECRET) {
    $env:JWT_SECRET = & .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
}
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Open [API health](http://127.0.0.1:8000/api/health) or [interactive API documentation](http://127.0.0.1:8000/docs). The default persistent database is `backend/events.db` when launched from this directory.

### 2. Install and start the frontend

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Open the URL printed by Vite, usually [localhost:5173](http://localhost:5173). Start with an empty database: create an administrator, add a future event with seats, then register a separate regular user to try search, booking and cancellation.

### 3. Create an administrator

In another terminal, from `backend/`, run `.\.venv\Scripts\python.exe -m app.create_admin`. Enter a name, email and password at the prompts. Password entry is hidden. The CLI uses the same database as the API; supply the same custom `DATABASE_URL` if applicable. An existing email is rejected without promoting the account. Both roles use the same login page. Public registration always creates a regular user. New passwords must be 8–128 characters and contain a non-whitespace character.

### Configuration

| Variable | Used by | Meaning |
|---|---|---|
| `DATABASE_URL` | API, CLI and Alembic | Defaults to `sqlite:///./events.db`. Relative SQLite paths resolve from the working directory. Set before starting the process. |
| `JWT_SECRET` | API | Use a random signing key of at least 32 bytes, shared across API processes. The example generates one for this shell. For persistent sessions, supply the same key on restart through protected configuration. Rotation invalidates existing tokens. |
| `API_PROXY_TARGET` | Vite development server | Defaults to `http://127.0.0.1:8000`. The frontend calls relative `/api` URLs. A production host must route that prefix to FastAPI. |

## Architecture and project structure

| Path | Responsibility |
|---|---|
| `backend/app/` | FastAPI routes, Pydantic validation, JWT and role dependencies, SQLAlchemy models, session lifecycle and admin CLI |
| `backend/alembic/` | Migrations for users, events and bookings, using the application's database configuration |
| `backend/tests/` | Pytest API, model, access-control, concurrency and rollback tests using temporary SQLite databases |
| `frontend/src/` | React, TypeScript and React Router screens; shared fetch client; Tailwind CSS and responsive styles; Lucide icons |
| `frontend/src/tests/` | Vitest and React Testing Library workflow tests with API responses isolated at the network boundary |
| `screenshots/`, `docs/` | Application captures, [verification report](docs/TEST_REPORT.md) and [submission checklist](docs/ASSESSMENT_CHECKLIST.md) |

The browser sends JSON to FastAPI. Login returns a bearer token and public user identity. The frontend keeps the session in tab-scoped storage. The server verifies the HS256 signature, 30-minute expiry and subject, loads the current user and enforces roles and booking ownership. Passwords are hashed with Argon2id.

## API reference

All paths below start with `/api`. Authenticated requests send `Authorization: Bearer <access_token>`.

| Method and path | Access | Request or result |
|---|---|---|
| POST `/auth/register` | Public | `name`, `email`, `password`; returns public identity, HTTP 201 |
| POST `/auth/login` | Public | `email`, `password`; returns `access_token`, `token_type`, `user` |
| POST `/events` | Admin | Create an event using the fields below; HTTP 201 |
| GET `/events` | Signed in | Upcoming events ordered by UTC event time, then ID |
| GET `/events/search` | Signed in | Combine `name`, `venue`, `category`, `start_date`, `end_date`, `min_price`, `max_price` |
| PUT `/events/{id}` | Admin | Replace event fields; optional `expected_seats_available` query parameter guards inventory |
| DELETE `/events/{id}` | Admin | HTTP 204 on success; HTTP 409 for any booking history, including cancellations |
| POST `/events/{id}/add-seats` | Admin | Add a positive integer increment, e.g. `{"seats": 50}` |
| POST `/events/{id}/book` | Signed in | Reserve tickets, e.g. `{"tickets": 2}`; HTTP 201 |
| GET `/bookings/me` | Signed in | Own confirmed and cancelled bookings, newest first, with historical prices |
| POST `/bookings/{id}/cancel` | Booking owner | Cancel once before the event starts and restore its seats |

Event creation and replacement accept `event_code`, `name`, `venue`, `category`, `event_datetime` (with UTC offset), `ticket_price` (integer paise) and `seats_available` (non-negative integer). Event codes are unique. Search uses case-insensitive partial name and venue matching, exact category matching ignoring case, inclusive UTC calendar dates and inclusive integer paise bounds. Empty searches return all upcoming events.

## Transactions and limitations

- Booking and cancellation acquire SQLite's writer reservation with `BEGIN IMMEDIATE` before reading price, status or inventory. Seat changes and the booking record commit together. A failure rolls back both writes. SQLite serializes writers; concurrent writes can wait under contention.
- The server computes the total using integer paise and stores the price at booking. Editing an event price does not change existing booking totals. Restrictive foreign keys preserve booking history.
- The administrator editor sends the expected seat count. The API compares that count inside the SQL UPDATE. A conflict returns HTTP 409 with current availability and leaves the draft available for review. Clients omitting the parameter can overwrite stale values. The check cannot detect concurrent metadata edits or a seat count that changed and later returned to its original value.
- SQLite's built-in case-insensitive matching covers ASCII. Full Unicode case folding is outside the current search implementation.

## Tests

From `backend/`, run `.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing`. From `frontend/`, run `npm.cmd test`, `npm.cmd run lint` and `npm.cmd run build`. The build includes the TypeScript check.

The working-tree submission candidate passed **113 backend tests and 25 frontend tests (138 total)**. Backend statement coverage was **98%**, including **100%** for the booking module. See the [test report](docs/TEST_REPORT.md) for the clean-install results, browser evidence and maintenance warnings.

## My AI Usage

ChatGPT was used for assessment planning. The planning conversation is a separate submission artifact; its original export is pending.

OpenAI Codex wrote tests and implementation for the backend foundation, authentication, events, search, booking and cancellation. It generated migrations, implemented the administrator CLI, and tested rollback, concurrency and access control. For the React application, Codex set up the toolchain, wrote behaviour tests before implementing the workflows, and integrated the user and administrator screens with the API.

Codex also reproduced the stale-inventory issue, added the guarded update and tested a conflict using two browser sessions. It captured screenshots and prepared the verification documentation. See the [submission checklist](docs/ASSESSMENT_CHECKLIST.md) for the Git attribution audit and outstanding original conversation histories.
