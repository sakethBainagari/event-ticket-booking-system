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

## My AI Usage

OpenAI Codex assisted with Phase 2 event management tests, implementation and migration verification.

OpenAI Codex wrote the booking and cancellation tests, implementation and migration, and ran the backend suite and migration checks.

OpenAI Codex wrote Phase 1 tests and implementation for the user model, database migration, Argon2id password hashing, registration, login, JWT authentication, administrator authorization and the administrator CLI. Codex ran the backend tests, verified migrations and wrote setup instructions. Human review is pending.
