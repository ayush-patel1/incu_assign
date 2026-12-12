# Eventra — Event Ticket Booking System

[Open the live demo](https://eventra-nitrr.vercel.app) · [Low-level design](#low-level-design)

Eventra is a full-stack event ticket booking platform developed as part of the Incubyte TDD Kata. It enables users to discover upcoming events, search and filter listings, reserve tickets, manage bookings, and cancel reservations. Administrators can create events, update event details, and manage ticket availability.

The application focuses on secure authentication, transactional consistency, business rule validation, responsive design, and automated testing.

Bookings are simulated, and no actual payments are collected.

![Eventra on desktop](docs/hero.jpg)

[Mobile View](docs/mobile.jpg) · [Checkout](docs/checkout.jpg) · [My Bookings](docs/bookings.jpg) · [Test Report](docs/test-report.md)

## Features

### User Features

- Secure user registration and login.
- Browse upcoming events.
- Search events by name, venue, and category.
- Filter events by date and ticket price.
- Book multiple tickets based on availability.
- View personal booking history.
- Cancel bookings before the event starts.
- Responsive interface across desktop and mobile devices.

### Admin Features

- Create new events.
- Update existing event details.
- Remove events from public listings.
- Add additional seats to events.
- Manage ticket prices and availability.
- Role-based access control.

### System Features

- JWT-based authentication.
- Persistent database storage.
- Transactional booking and cancellation operations.
- Concurrent booking protection.
- Duplicate event code prevention.
- Server-side request validation.
- Automated backend and browser testing.

## Tech Stack

| Layer | Technology |
| --- | --- |
| Frontend | React, TypeScript |
| Styling | Tailwind CSS, CSS3 |
| Build Tool | Vite |
| Backend | Python, FastAPI |
| Database | SQLite |
| Authentication | JWT, bcrypt |
| Validation | Pydantic |
| API Documentation | Swagger UI, OpenAPI |
| Backend Testing | Pytest, pytest-cov |
| End-to-End Testing | Playwright |
| Version Control | Git, GitHub |

## Run Locally

### Prerequisites

Ensure the following tools are installed:

- Python 3.12
- Node.js 24
- npm
- Git

The following commands use Bash. Windows users can use WSL or the PowerShell alternatives provided below.

### Clone the Repository

```bash
git clone https://github.com/ayush-patel1/incu_assign.git
cd incu_assign
```

### Backend Setup

Navigate to the backend directory:

```bash
cd backend
```

Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

For Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Generate a secure JWT secret:

```bash
export JWT_SECRET="$(python -c 'import secrets; print(secrets.token_hex(32))')"
```

For Windows PowerShell:

```powershell
$env:JWT_SECRET = python -c "import secrets; print(secrets.token_hex(32))"
```

Initialize the database and populate sample events:

```bash
python manage.py --seed
```

Start the backend server:

```bash
python -m uvicorn app:create_app --factory --reload
```

The backend will be available at:

- API: http://127.0.0.1:8000
- Swagger Documentation: http://127.0.0.1:8000/docs

The SQLite database is created automatically. The seed command inserts six sample events and skips existing event codes when executed again.

### Environment Variables

| Variable | Description | Default |
| --- | --- | --- |
| `JWT_SECRET` | Secret key used to sign authentication tokens | Required |
| `DB_PATH` | Path to the SQLite database | `backend/eventra.db` |

Keep the JWT secret private and consistent across application restarts. Changing the secret invalidates previously issued tokens.

### Frontend Setup

Open a new terminal from the repository root:

```bash
cd frontend
npm ci
npm run dev
```

Open the application:

http://127.0.0.1:5173

The frontend development server proxies API requests to the FastAPI backend.

### Getting Started with the Application

1. Open the application.
2. Select **Explore Events**.
3. Register a new account or log in.
4. Browse or filter upcoming events.
5. Select an event and choose the number of tickets.
6. Confirm the booking.
7. Navigate to **My Bookings** to view or cancel reservations.

### Admin Access

Register a user account through the application.

Stop the backend server and run the following command from the backend directory with the virtual environment activated:

```bash
python manage.py --admin organizer@example.org
```

Replace `organizer@example.org` with the registered email address.

Restart the backend:

```bash
python -m uvicorn app:create_app --factory --reload
```

Sign out and log in again. The **Manage** section will now be available for event administration.

Admin privileges can only be assigned through authorized local database access. No default admin credentials are provided.

![Upcoming events and filters](docs/catalog.jpg)

## Low-Level Design

A booking changes two records together. It reduces the event's available seats and records the total at the current ticket price. Cancellation reverses the inventory change and keeps the booking for the customer's history.

[Components](#components-and-request-routing) · [Schema](#sqlite-schema) · [Access control](#authentication-and-permissions) · [Booking](#reserving-tickets) · [Cancellation](#cancelling-a-booking) · [Admin edits](#concurrent-admin-edits) · [Vercel](#persistence-on-vercel)

### Components and request routing

```mermaid
flowchart TD
    App["App · navigation and state"] --> Hero["Hero · navigation"]
    App --> Catalog["Catalog and Tickets · lists"]
    App --> Dialog["Dialog · forms"]
    Catalog -->|Select action| Dialog
    App -->|Load lists| Client["api.ts · HTTP client"]
    Dialog -->|Submit| Client
    Client -->|JSON over HTTP| API["FastAPI · create_app"]
    Models["Pydantic request models"] -->|Validate input| API
    API -->|Open transaction| Storage["storage.py · database"]
    Storage --> DB[("SQLite")]
```

| Source | Responsibility |
| --- | --- |
| [main.tsx](frontend/main.tsx) | Owns the current page, pending destination after login, search query and selected action. A revision counter triggers a fresh read after a mutation. The effect cleanup ignores obsolete responses. |
| [Catalog.tsx](frontend/Catalog.tsx) | Builds search parameters, renders event cards and booking history, and passes the selected event or booking to the dialog. |
| [Dialog.tsx](frontend/Dialog.tsx) | Collects input, shows the ticket total and submits the action. A successful reservation opens **My bookings**. |
| [api.ts](frontend/api.ts) | Attaches the bearer token, decodes API errors and clears an expired session on HTTP 401. |
| [models.py](backend/models.py) | Defines the request contracts for credentials, events, ticket quantities and additional seats. |
| [app.py](backend/app.py) | Registers routes and authorization dependencies. The handlers perform business checks and execute parameterized SQL. |
| [storage.py](backend/storage.py) | Selects the database file, enables foreign keys, manages transactions and maps event rows to public fields. |

**Search path.** Both event listing routes use the same query. It excludes deleted events and requires a start time later than the current UTC time. Text filters match substrings in the name, venue and category. Date and price bounds are inclusive. The query sorts by start time and then by event ID, so simultaneous events have a stable order.

### SQLite schema

```mermaid
erDiagram
    users ||--o{ bookings : places
    events ||--o{ bookings : receives
    users {
        INTEGER id PK
        TEXT email UK
        BLOB password "bcrypt hash"
        INTEGER admin "default 0"
    }
    events {
        INTEGER id PK
        TEXT code UK "case insensitive"
        TEXT name
        TEXT venue
        TEXT category
        TEXT starts_at "UTC"
        INTEGER cents "price in paise"
        INTEGER seats "remaining inventory"
        INTEGER deleted "default 0"
    }
    bookings {
        INTEGER id PK
        INTEGER user_id FK
        INTEGER event_id FK
        INTEGER tickets
        INTEGER total_cents "total in paise"
        TEXT booked_at "UTC"
        TEXT status "confirmed or cancelled"
    }
```

- **Inventory.** The database checks that `events.seats >= 0`. Each booking stores a quantity. There are no individual seat assignments or temporary holds.
- **Money.** The API accepts rupees with up to two decimal places. The columns named `cents` and `total_cents` hold integer paise. Two tickets at ₹199.50 produce a stored total of 39,900 paise. A later price change leaves that total unchanged.
- **History.** The booking stores its own quantity, timestamp, status and total. The history query joins the current event name, venue, category, code and start time. Editing those fields changes what appears on an existing booking.
- **Removal.** Deleting an event sets `deleted = 1`. Its code stays reserved, its bookings remain visible and new booking attempts return 404. Existing reservations follow the usual cancellation rules.

### Authentication and permissions

Registration lowercases the email and stores a salted bcrypt hash. The database assigns new accounts a non-admin role. A local operator can promote a registered account with [manage.py](backend/manage.py).

```mermaid
sequenceDiagram
    participant UI as React client
    participant API as FastAPI
    participant DB as SQLite
    UI->>API: POST /api/auth/login
    API->>DB: Look up normalized email
    DB-->>API: Account and password hash
    API->>API: Verify password with bcrypt
    alt Invalid credentials
        API-->>UI: 401 Invalid email or password
    else Valid credentials
        API-->>UI: JWT, email and admin flag
        UI->>UI: Save session in sessionStorage
    end
    UI->>API: Protected request with bearer token
    API->>API: Verify HS256 signature, expiry and subject
    alt Invalid or expired token
        API-->>UI: 401 Sign in again
    else Valid token
        API->>DB: Load user ID and current role
        DB-->>API: Account or missing row
        alt Account missing
            API-->>UI: 401 Sign in again
        else Admin route without admin role
            API-->>UI: 403 Forbidden
        else Access granted
            API->>API: Run route handler
        end
    end
```

The token expires after eight hours. React uses the login response to decide whether to display **Manage**. FastAPI reads the current role from SQLite for each protected request. The cancellation handler separately checks the booking owner, including when the caller is an administrator.

### Reserving tickets

For a signed-in caller, `Tickets` requires a strict integer from 1 through 1,000,000. Invalid quantities return 422 before the handler changes inventory. The server calculates the total from the price it reads inside the transaction.

```mermaid
sequenceDiagram
    participant UI as Booking dialog
    participant API as book()
    participant DB as SQLite
    UI->>API: POST /api/events/{eid}/book
    API->>DB: BEGIN IMMEDIATE
    API->>DB: Read active event by ID
    alt Missing or deleted
        API->>DB: Roll back
        API-->>UI: 404 Event not found
    else Started or insufficient seats
        API->>DB: Roll back
        API-->>UI: 409 Booking conflict
    else Available
        API->>API: Multiply tickets by unit price in paise
        API->>DB: Subtract tickets from seats
        API->>DB: Insert confirmed booking
        API->>DB: Commit both changes
        API-->>UI: 201 ID, total and status
        UI->>API: GET /api/bookings/me
        API-->>UI: Bookings ordered by descending ID
    end
```

This sequence shows the local SQLite path. An exception between the two writes rolls back the seat deduction. On Vercel, the middleware also has to publish the changed database before the client receives success.

**Last-seat example.** Two local requests each ask for the final seat. The first writer takes the SQLite write lock before reading availability. The second waits. Once the first commits, the second reads zero seats and returns 409. If the first rolls back, the second can still reserve the seat.

### Cancelling a booking

```mermaid
flowchart TD
    A["Begin write transaction"] --> B["Load booking and event start time"]
    B --> C{"Booking exists?"}
    C -->|No| D["404 · Missing booking"]
    C -->|Yes| E{"Caller owns booking?"}
    E -->|No| F["403 · Wrong owner"]
    E -->|Yes| G{"Confirmed and before start?"}
    G -->|No| H["409 · Already cancelled or started"]
    G -->|Yes| I["Set status to cancelled"]
    I --> J["Return the booked quantity to seats"]
    J --> K["Commit and return cancelled status"]
    D --> R["Roll back without changing seats"]
    F --> R
    H --> R
```

The number of seats returned comes from the stored booking. A second cancellation sees the changed status and cannot restore seats twice. **Completed** is a display label for a confirmed booking whose event has started. The database stores only `confirmed` and `cancelled` through these handlers.

### Concurrent admin edits

```mermaid
sequenceDiagram
    participant Admin as Organizer
    participant API as Events API
    participant DB as SQLite
    Admin->>API: Load events in Manage
    API-->>Admin: Event with 3 available seats
    Note over API,DB: A customer books one ticket
    API->>DB: Commit booking with 2 seats remaining
    Admin->>API: PUT event with If-Match "3"
    API->>DB: BEGIN IMMEDIATE and read current seats
    DB-->>API: 2 seats
    API->>DB: Roll back stale update
    API-->>Admin: 409 Reload the event
```

The editor sends the original seat count in `If-Match`. The header is optional for direct API callers and compares only the seat count. Two edits to the venue can still overwrite each other if availability stays the same. The **Add seats** action uses an atomic increment instead of replacing the entire event.

### Persistence on Vercel

The local API shares one SQLite file. On Vercel, [api/index.py](api/index.py) wraps the same handlers with [hosted.py](backend/hosted.py). Each request gets a temporary database. A conditional upload coordinates writes across function instances.

```mermaid
sequenceDiagram
    participant Client as Client
    participant MW as Snapshot middleware
    participant Blob as Private Blob
    participant API as FastAPI and SQLite
    Client->>MW: API request
    MW->>Blob: Read storage version
    alt Snapshot exists
        MW->>Blob: Download uncached database
        Blob-->>MW: SQLite bytes
    else No snapshot yet
        MW->>MW: Use seeded database
    end
    MW->>API: Bind request file and run handler
    API-->>MW: Local result
    alt Read, rejected request or unchanged file
        MW-->>Client: Return handler response
    else Successful mutation
        MW->>Blob: Create once or replace matching version
        alt Version changed
            Blob-->>MW: Conditional write rejected
            MW-->>Client: 409 Refresh and retry
        else Snapshot saved
            Blob-->>MW: Write accepted
            MW-->>Client: Return handler response
        end
    end
```

The middleware uses the storage metadata version for writes. A request-scoped `ContextVar` directs database calls to the temporary file. Cleanup resets the binding and removes the file. Storage HTTP failures return 503.

**Trade-off.** Each request reads the whole database, and each successful change replaces the snapshot. Even bookings for different events can conflict. A shared transactional database would avoid copying the file and allow finer-grained concurrency at higher traffic levels.

### Design checks

| Scenario | Expected outcome | Automated test |
| --- | --- | --- |
| Six requests compete for three seats | Three bookings succeed and no seats remain | [test_race](backend/test_api.py#L120) |
| Three cancellations target one booking | One succeeds and two return 409 | [test_concurrent_cancel](backend/test_api.py#L172) |
| The ticket price changes after purchase | The stored total stays the same | [test_booking](backend/test_api.py#L91) |
| An old admin form would restore a sold seat | The API rejects the edit | [test_stale_admin_form](backend/test_api.py#L183) |
| Two hosted instances share a store | The second can log in and a rejected write leaves no booking | [test_shared_state_and_conflict](backend/test_hosted.py#L19) |
| Storage and download versions differ | The upload uses the storage version | [test_write_uses_storage_version_not_delivery_etag](backend/test_hosted.py#L34) |

## API Documentation

Interactive API documentation is available through Swagger UI:

http://127.0.0.1:8000/docs

### Authentication

| Method | Endpoint | Description | Access |
| --- | --- | --- | --- |
| POST | `/api/auth/register` | Register a new user | Public |
| POST | `/api/auth/login` | Authenticate a user | Public |

### Events

| Method | Endpoint | Description | Access |
| --- | --- | --- | --- |
| GET | `/api/events` | Retrieve upcoming events | Authenticated |
| GET | `/api/events/search` | Search and filter events | Authenticated |
| POST | `/api/events` | Create an event | Admin |
| PUT | `/api/events/{id}` | Update event details | Admin |
| DELETE | `/api/events/{id}` | Remove an event | Admin |
| POST | `/api/events/{id}/add-seats` | Increase seat availability | Admin |

### Bookings

| Method | Endpoint | Description | Access |
| --- | --- | --- | --- |
| POST | `/api/events/{id}/book` | Book tickets for an event | Authenticated |
| GET | `/api/bookings/me` | Retrieve personal bookings | Authenticated |
| POST | `/api/bookings/{id}/cancel` | Cancel a booking | Booking Owner |

### Authentication Header

Protected endpoints require a valid JWT token:

```http
Authorization: Bearer <token>
```

### Search Parameters

The event search endpoint supports the following optional query parameters:

| Parameter | Description |
| --- | --- |
| `name` | Event name |
| `venue` | Event venue |
| `category` | Event category |
| `date_from` | Starting date |
| `date_to` | Ending date |
| `min_price` | Minimum ticket price |
| `max_price` | Maximum ticket price |

### Booking Request

```http
POST /api/events/{id}/book
```

```json
{
  "tickets": 2
}
```

### Add Seats Request

```http
POST /api/events/{id}/add-seats
```

```json
{
  "seats": 50
}
```

## Business Rules

The application implements the following business rules specified in the assessment.

| Business Rule | Implementation |
| --- | --- |
| Unique Event Code | Duplicate event codes are rejected during event creation and updates. |
| Valid Ticket Quantity | Ticket quantities must be positive whole numbers. |
| Seat Availability | Bookings cannot exceed the available seat count. |
| Upcoming Events | Events that have already started cannot be booked. |
| Booking Persistence | Successful bookings are stored with user, event, quantity, price, timestamp, and status. |
| Price Consistency | Existing bookings retain their original total price. |
| Cancellation Ownership | Only the user who created a booking can cancel it. |
| Cancellation Deadline | Bookings can only be cancelled before the event starts. |
| Seat Restoration | Successful cancellations return tickets to the available inventory. |
| Duplicate Cancellation | A cancelled booking cannot be cancelled again. |
| Admin Authorization | Event management and seat additions require administrator privileges. |
| Transactional Consistency | Database transactions protect inventory against conflicting operations. |

## Verify the Project

### Testing Strategy

The project uses automated testing to validate API behavior, authentication, authorization, business rules, database consistency, and critical user workflows.

The testing strategy covers:

- User registration and authentication.
- Protected endpoint authorization.
- Event creation, updates, and removal.
- Duplicate event code validation.
- Event search and filtering.
- Ticket quantity validation.
- Insufficient seat availability.
- Prevention of bookings for past events.
- Booking price preservation.
- Cancellation ownership and deadlines.
- Duplicate cancellation prevention.
- Concurrent booking and inventory consistency.
- End-to-end booking and cancellation workflows.

### Test-Driven Development

The project uses automated tests to define and validate expected application behavior, with particular emphasis on backend business rules and edge cases.

The Red-Green-Refactor approach consists of:

1. **Red:** Define the expected behavior through a failing test.
2. **Green:** Implement the functionality required to satisfy the test.
3. **Refactor:** Improve the implementation while maintaining passing tests.

The repository's commit history provides the development record.

### Backend Tests

From the repository root, ensure the backend virtual environment is activated.

Run:

```bash
cd backend
python -m pytest -v
```

Generate a coverage report:

```bash
python -m pytest -v \
  --cov=app \
  --cov=models \
  --cov=storage \
  --cov-report=term-missing
```

### Frontend Build

From the repository root:

```bash
cd frontend
npm run build
```

The production build is generated in `frontend/dist`.

### End-to-End Tests

From the repository root, with the backend virtual environment activated:

```bash
python -m pip install playwright==1.62.0
python -m playwright install chromium
bash tests/run-browser.sh
```

Stop any existing development servers before running the browser tests.

The test runner starts the required servers, creates an isolated test database, executes the browser tests, and cleans up the temporary database afterward.

To regenerate application screenshots:

```bash
SCREENSHOTS=1 bash tests/run-browser.sh
```

### Test Report

Detailed test execution results and coverage information are available in the following report:

[View Test Report](docs/test-report.md)

## Application Screenshots

### Homepage

![Eventra Homepage](docs/hero.jpg)

### Event Discovery

![Event Discovery](docs/catalog.jpg)

### Ticket Booking

![Ticket Booking](docs/checkout.jpg)

### My Bookings

![My Bookings](docs/bookings.jpg)

### Mobile Interface

![Mobile Interface](docs/mobile.jpg)

## My AI Usage

### AI Tools Used

OpenAI Codex through ChatGPT was used as an AI-assisted development tool throughout this assessment.

### How AI Was Used

AI assisted with the following aspects of the project:

| Development Area | AI Assistance |
| --- | --- |
| Architecture | Designing the application structure, REST API, and database schema |
| Backend Development | Implementing authentication, event management, booking operations, and validation |
| Frontend Development | Building responsive interfaces, reusable components, and API integration |
| Testing | Generating and executing automated tests for business rules and edge cases |
| Debugging | Identifying implementation issues and developing appropriate fixes |
| Refactoring | Improving code organization, readability, and maintainability |
| Documentation | Preparing setup instructions, API documentation, and test reports |
| Version Control | Assisting with commit preparation and repository management |

### Reflection on AI-Assisted Development

I asked Codex to adapt a video-led landing page design for Eventra and supplied the assessment’s booking rules and testing requirements. Codex generated the implementation and tests, ran the checks, and helped deploy the app to Vercel.

The most useful tests made the business rules measurable. When six requests competed for three seats, exactly three bookings could succeed. When three cancellation requests targeted one booking, the seats had to be restored exactly once.

One failure showed why these checks matter. An organizer could open an edit form, leave it open while a customer booked a seat, then accidentally restore the old seat count by saving the form. The [regression test](https://github.com/ayush-patel1/incu_assign/commit/c113cbe) reproduced the problem. The [fix](https://github.com/ayush-patel1/incu_assign/commit/3239921) checks the original count inside the write transaction and rejects a stale update.

The lesson I would carry into another project is to describe what must remain true after competing actions, then verify that outcome against the stored data.

### AI Conversation History

The [session index](prompts/README.md) links to two original JSON pages. The archive is incomplete. Additional pages and any other assessment sessions are still required.

## Deployment

The [Vercel demo](https://eventra-nitrr.vercel.app) serves the React app and routes API calls to FastAPI. Register a test account to explore the six sample events. No payment details are required.

For this demo, the serverless function downloads a private SQLite snapshot from Vercel Blob and uses a temporary database per request. Successful writes replace the snapshot only if the original storage version still matches. If another request changed it, reload and retry. This design is intended for small datasets. The project requires a private Blob store with `BLOB_READ_WRITE_TOKEN` and a persistent `JWT_SECRET` in production.

### Self-hosting

The frontend can be built for production using:

```bash
cd frontend
npm ci
npm run build
```

The generated static files are available in:

```text
frontend/dist
```

The backend can be started using:

```bash
cd backend
python -m uvicorn app:create_app --factory --host 0.0.0.0 --port 8000
```

For production deployment:

- Serve the frontend production build through a static hosting service or reverse proxy.
- Route `/api/` requests to the FastAPI backend.
- Configure a secure and persistent `JWT_SECRET`.
- Configure a persistent writable volume for the SQLite database.
- Enable HTTPS for secure communication.
- Restrict administrative access to authorized users.

The current SQLite architecture is suitable for small-scale deployments. A production system with higher write concurrency could use PostgreSQL as an alternative.

## Credits

- Event photographs: [Unsplash](https://unsplash.com/)
- Typography: [Inter](https://rsms.me/inter/)
- Icons: [Lucide](https://lucide.dev/)
- Font distribution: [Fontsource](https://fontsource.org/)

Original event photograph sources:

- [Music](https://images.unsplash.com/photo-1470229722913-7c0e2dbbafd3)
- [Festival](https://images.unsplash.com/photo-1492684223066-81342ee5ff30)
- [Theatre](https://images.unsplash.com/photo-1506157786151-b8491531f063)
- [Sports](https://images.unsplash.com/photo-1461896836934-ffe607ba8211)
- [Food](https://images.unsplash.com/photo-1511795409834-ef04bbd61622)
- [Community](https://images.unsplash.com/photo-1501386761578-eac5c94b800a)

All sample event listings are fictional and provided for demonstration purposes.

## Author

**Ayush Patel**

- GitHub: [ayush-patel1](https://github.com/ayush-patel1)
- LinkedIn: [Ayush Patel](https://www.linkedin.com/in/ayush-patel05/)

---

Developed as part of the **Incubyte TDD Kata — Event Ticket Booking System** assessment.
