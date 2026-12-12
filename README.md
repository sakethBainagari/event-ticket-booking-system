# Event Ticket Booking System

## Project Overview

The Event Ticket Booking System is a full-stack web application that allows users to discover upcoming events, search and filter events, book tickets, view their bookings and cancel tickets. Administrators can create, update and delete events and manage seat availability.

## Objective

This project is being developed as part of the Incubyte Software Craftsperson Apprenticeship assessment. The main objective is to demonstrate full-stack development, Test-Driven Development (TDD), clean coding practices, database management and responsible AI-assisted development.

## Technology Stack

- **Frontend:** React, TypeScript, HTML5, CSS3, Tailwind CSS
- **Backend:** Python, FastAPI
- **Database:** SQLite
- **ORM:** SQLAlchemy
- **Authentication:** JWT
- **Testing:** Pytest, Vitest, React Testing Library
- **Version Control:** Git and GitHub

## Development Approach

The project will be developed incrementally using the Red-Green-Refactor TDD approach, with meaningful tests, frequent Git commits and transparent AI usage.

## Project Status

Currently under development.

## Phase 1 authentication

From the repository root, run these PowerShell commands for local development. The assignment generates a random JWT signing key for the current shell without printing it.

```powershell
cd backend
$env:JWT_SECRET = & .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.create_admin
```

Enter the administrator's name, email and password at the prompts. Password input is hidden. Passwords must contain 15–128 characters and at least one non-whitespace character. An existing email is rejected, including one belonging to a regular user. The CLI uses the same `DATABASE_URL` as the API and defaults to `events.db` in the working directory.

Start the API in the same shell with `.\.venv\Scripts\python.exe -m uvicorn app.main:app`. For a persistent installation, supply the same randomly generated `JWT_SECRET` to all API processes through a secret manager or protected environment configuration. Changing it invalidates previously issued tokens.

Public registration at `POST /api/auth/register` accepts JSON fields `name`, `email` and `password` and creates a regular user. Login at `POST /api/auth/login` accepts `email` and `password` and returns a bearer access token valid for 30 minutes. Protected routes use the `Authorization: Bearer <access_token>` header.

## Event management

Authenticated users can list upcoming events. Administrators can create, replace and delete events, and increase seat inventory with `POST /api/events/{id}/add-seats` using `{"seats": 50}`. Event times require a timezone offset and are returned in UTC. Ticket prices are integers in paise.

An event with any booking history, including cancelled bookings, returns HTTP 409 on deletion. A restrictive foreign key preserves the history.

Authenticated users can book tickets with `POST /api/events/{id}/book` and a body such as `{"tickets": 2}`, view their history with `GET /api/bookings/me`, and cancel their own confirmed booking before the event starts with `POST /api/bookings/{id}/cancel`. Booking prices are saved in paise. Inventory and booking changes commit together.

## Frontend development

From `frontend/`, run `npm ci` and `npm run dev` to open the Eventora development shell. The Vite server forwards relative `/api` requests to `http://127.0.0.1:8000`. Set `API_PROXY_TARGET` in the frontend's local environment to use another backend. Production hosting will need to route `/api` to FastAPI.

Run `npm test` for component tests, `npm run lint` for ESLint, and `npm run build` for TypeScript checking and the production bundle.

Start FastAPI from `backend/` using the migration and JWT setup above, then run Vite from `frontend/`. Register or log in at the URL printed by Vite. Admin login uses the same form with an account created through the backend CLI. Session storage retains the bearer token across refreshes in the same tab. The API checks privileges on every protected operation.

The administrator editor reads current availability before sending a full event update. A concurrent booking between that read and the PUT can still be overwritten by the existing API. Use the dedicated Add seats action for increments.

Maintenance item: npm reported that the installed ESLint 9 release is out of support. Review compatibility with typescript-eslint before upgrading the lint toolchain.

## My AI Usage

**Frontend implementation.** OpenAI Codex implemented the user and administrator screens, added public user information to the login response, and ran the frontend behaviour tests, backend regression tests, TypeScript, ESLint and build checks.

**Frontend behaviour tests.** OpenAI Codex wrote Stage B workflow tests for authentication, discovery, bookings and event administration, and backend contract tests for the public identity returned at login.

**Frontend foundation.** OpenAI Codex configured React, TypeScript, Vite, Tailwind CSS, React Router and the frontend test environment. Codex wrote the initial Eventora shell and its smoke test.

I used OpenAI Codex for backend development, testing and documentation.

- **Backend foundation.** Codex wrote the health endpoint, configured the SQLite engine and SQLAlchemy session dependency, and set up Alembic. It wrote and ran tests against temporary databases.
- **Phase 1 — Authentication and authorization.** Codex wrote the user model and migration, registration and login endpoints, Argon2id password handling, JWT verification, administrator access checks and administrator CLI. It wrote and ran the authentication tests and documented the setup.
- **Phase 2 — Event management.** Codex wrote the event model, migration and endpoints for creating, listing, updating and deleting events and adding seats. It wrote tests for permissions, validation and concurrent seat additions, and verified the migration.
- **Phase 3 — Event search.** Codex wrote the search endpoint and its tests, including combined filters, UTC date boundaries, price ranges, stable ordering and literal wildcard characters.

- **Phases 4 and 5 — Booking and cancellation.** Codex wrote the tests first and confirmed all 31 new cases failed before implementation. It then generated the booking model, migration and endpoints for booking tickets, viewing personal booking history and cancelling bookings.

Codex ran the full backend suite after implementation. All 108 tests passed with 97% application statement coverage. The tests checked that failed writes rolled back and that concurrent requests could neither oversell tickets nor restore seats twice. Codex also verified the migration upgrade and downgrade on a temporary SQLite database.

