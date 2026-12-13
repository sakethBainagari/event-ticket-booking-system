# Eventora verification report

**Submission-candidate run · 13 December 2026 · Windows**

The test input was a fresh temporary copy of the 65 tracked files at `78dbc12`, using their working-tree contents. This included the three pending password-length edits. No existing virtual environment, node_modules, build output, signing key or application database was copied. The final README and submission documents are documentation-only additions. These results apply to that candidate; the password changes were subsequently committed. The checkpoint hash above refers to the retrospectively attributed history. The correction preserved its tree and did not rerun these tests.

## Administrator interface follow-up

The dedicated administrator login RED run failed all four new tests because the route and link were missing. After implementation, 113 backend tests passed with the existing Starlette TestClient warning. After the navigation update, 30 frontend tests passed across six files, including the administrator redirect and customer-navigation regression. ESLint, TypeScript and the production build passed. The built administrator routes also returned HTTP 200 in the earlier local Vite preview check. Browser and clean-install evidence below predates these updates.

## Final automated rerun

On 13 December 2026, local main at a2cc82b passed 113 backend tests (one Starlette TestClient warning) and 25 frontend tests. Backend statement coverage was 98% (395 of 405), with 100% for bookings. Published main at d5d3935 differed only in README.md.

From backend/, run the virtual environment Python with -m pytest --cov=app --cov-report=term and -m pip check. Both passed. With DATABASE_URL pointing to a fresh temporary SQLite file, -m alembic upgrade head and -m alembic check passed through revision 382f460af4a5 with no schema drift. From frontend/, npm.cmd test and npm.cmd run typecheck, lint and build passed when run individually. The clean installation and browser checks below are earlier evidence.


## Executed for this report

| Check | Result |
|---|---|
| Clean Python installation | Python 3.11.5; created a new venv, installed `backend/requirements.txt`, and ran `pip check`: no broken requirements. |
| Backend suite | **113 passed, 1 warning in 12.31s**. Pytest 9.2.0. |
| Statement coverage | **395/405 statements, 98%** as reported by pytest-cov. Booking module **71/71, 100%**. |
| Clean frontend installation | Node 24.19.0, npm 11.17.0; `npm ci` completed from the lockfile. npm reported zero known vulnerabilities in that install. |
| Frontend suite | **25 passed in 5 files**, 10.53s. Vitest 4.1.12, jsdom and React Testing Library. |
| Static checks and build | ESLint passed. TypeScript passed as the first step of `npm run build`. Vite 7.3.8 emitted HTML, CSS and JS in 4.56s. |
| Database | Empty temporary SQLite file → upgrade to `382f460af4a5` → schema check → downgrade to base → upgrade again → schema check. Both checks reported “No new upgrade operations detected.” |
| Admin CLI and startup | Executed the admin CLI entry point with synthetic operator input. Started FastAPI and Vite on loopback. FastAPI health and Vite HTML responded. A login through Vite's API proxy returned HTTP 200 and the newly created admin role. |
| Total automated tests | **138 passed** across the two suites. |

### Backend coverage detail

| Module | Covered / statements | Reported coverage |
|---|---:|---:|
| auth | 87 / 88 | 99% |
| bookings | 71 / 71 | 100% |
| create_admin | 22 / 26 | 85% |
| database | 21 / 21 | 100% |
| events | 108 / 112 | 96% |
| main | 17 / 17 | 100% |
| models | 38 / 38 | 100% |
| passwords | 10 / 10 | 100% |
| tokens | 21 / 22 | 95% |

Coverage is measured for the backend application package. Frontend behaviour tests mock HTTP responses; browser evidence below exercises the integrated stack.

## Reproduce

Use the [installation and configuration commands](../README.md#run-locally) in a fresh copy. In `backend/` run:

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q --cov=app --cov-report=term-missing
```

For the migration round trip, select a new disposable database first. In the same directory:

```powershell
$testDb = Join-Path ([IO.Path]::GetTempPath()) ("eventora-" + [guid]::NewGuid() + ".db")
$env:DATABASE_URL = "sqlite:///" + $testDb.Replace('\', '/')
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m alembic downgrade base
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m alembic current
```

Leave the disposable URL set for a clean-install smoke test: configure `JWT_SECRET`, create an admin with the CLI and start Uvicorn as described in the README. In `frontend/`:

```powershell
npm.cmd ci
npm.cmd test -- --reporter=dot
npm.cmd run lint
npm.cmd run build
npm.cmd run dev
```

Visit the Vite URL and sign in with the temporary administrator. A new browser session can register a regular account.

## Previously recorded live-browser verification

Stage D used real headless Chrome, local FastAPI and Vite, separate synthetic admin and guest sessions, and a disposable SQLite database. These browser workflows were recorded during Stage D. The fresh-install run above independently checked service startup and proxied admin login.

- The guest registered, logged in, searched by venue, cleared filters, and booked the last two tickets. Availability went **2 → 0**, and the booking control displayed “Sold out.”
- With the admin PUT paused, a guest booking changed inventory. Releasing the PUT produced HTTP 409. The editor retained the draft, displayed zero remaining seats, and waited for a manual retry. The saved event price changed; the guest's two tickets still showed ₹125.50 each and ₹251.00 total.
- Cancellation retained a cancelled record and restored two seats. An admin added 50 seats, bringing availability to 52. An eligible event was deleted; booking history blocked deletion of the other event. The cancelled booking, updated venue and availability survived a backend restart.
- A regular user was denied an admin API operation. Advancing the browser clock beyond session expiry returned the browser to login. Backend tests separately verify server-side token expiry and signature rejection.
- The login, registration, discovery, filters, booking and cancellation dialogs, booking history, admin table and admin action dialogs were checked at **320, 390, 768, 1024 and 1440 px**. No page-level horizontal overflow was observed. Keyboard focus and Escape-to-trigger focus restoration were checked. [Six screenshots](../screenshots/).

## Warnings

Starlette's TestClient warned once that its HTTPX integration is deprecated. npm reported ESLint 9.39.5 is out of support and an install-script approval notice for esbuild. The clean installation, tests and production build succeeded with the submitted manifests. The npm audit result is a package-registry check at install time, not a security certification.
