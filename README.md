# Eventra — Event Ticket Booking System

[Open the live demo](https://eventra-nitrr.vercel.app)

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

## How It Works

### Architecture

Eventra follows a client-server architecture with a React single-page application, a FastAPI REST API, and a persistent SQLite database.

```text
┌──────────────────────────────┐
│       React Frontend         │
│  TypeScript · Tailwind CSS   │
└──────────────┬───────────────┘
               │
          REST API / JWT
               │
┌──────────────▼───────────────┐
│       FastAPI Backend        │
│ Authentication · Validation  │
│ Business Logic · Bookings    │
└──────────────┬───────────────┘
               │
       Database Transactions
               │
┌──────────────▼───────────────┐
│       SQLite Database        │
│   Users · Events · Bookings  │
└──────────────────────────────┘
```

### Authentication and Authorization

- Passwords are securely hashed using bcrypt.
- JWT tokens authenticate protected API requests.
- Authentication tokens expire after eight hours.
- User roles are validated against the database.
- Administrative operations are restricted to authorized administrators.
- Booking cancellation is restricted to the booking owner.

### Database Design

The application maintains three primary entities:

| Entity | Description |
| --- | --- |
| Users | Account credentials and authorization roles |
| Events | Event details, ticket prices, and seat availability |
| Bookings | User reservations, ticket quantities, total prices, timestamps, and booking status |

Each booking is associated with a user and an event. Booking records preserve the original transaction details even when event information is subsequently updated.

### Transaction Management

Booking and cancellation operations execute within database write transactions to maintain inventory consistency.

This ensures that:

- Concurrent booking requests cannot oversell available seats.
- Failed booking requests do not modify seat availability.
- Cancelled tickets are returned to the available inventory.
- Duplicate cancellation requests cannot restore seats multiple times.
- Concurrent administrative updates cannot silently overwrite changed inventory.

### Price and Date Management

Ticket prices are stored as integer paise to avoid floating-point precision issues.

Each booking preserves its total price at the time of reservation, ensuring that subsequent ticket price changes do not affect existing bookings.

Event timestamps are stored in UTC and displayed in the user's local timezone. Date filters operate on inclusive UTC calendar dates.

### Event Removal

Removing an event hides it from event discovery while preserving existing booking records and event code uniqueness.

Existing bookings remain accessible through the user's booking history.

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

AI-assisted development accelerated implementation and made it easier to explore architectural decisions, identify edge cases, and validate application behavior.

One particularly valuable application of AI was generating tests for concurrent booking requests and inventory consistency. These scenarios helped identify potential issues that might not be apparent during ordinary application usage.

Automated testing was essential for evaluating generated implementations against the assessment's business requirements. Passing builds alone were not considered sufficient evidence of correctness; backend tests and browser-based tests were used to validate different aspects of the application.

This experience reinforced the importance of treating AI-generated code as an implementation that requires verification rather than assuming correctness. Clear requirements, meaningful test cases, and iterative improvements are important for producing reliable and maintainable software.

AI-assisted development contributions are attributed through Git co-authorship trailers in accordance with the assessment guidelines.

### AI Conversation History

The AI conversation history is intended to be maintained in the following directory:

[prompts/](prompts/)

The complete original conversation transcripts are currently pending export and privacy review. This remains an outstanding assessment submission requirement.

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
