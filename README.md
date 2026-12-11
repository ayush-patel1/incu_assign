# Eventra

Find an event, reserve tickets and cancel before the starting time. Organizers can publish events, change details and add seats. This is an Incubyte event ticket booking kata. Bookings are simulated and no payment is collected.

![Eventra on desktop](docs/hero.jpg)

[Mobile](docs/mobile.jpg) · [Checkout](docs/checkout.jpg) · [My bookings](docs/bookings.jpg) · [Test report](docs/test-report.md)

## Run locally

Use Python 3.12, Node.js 24 and npm. The examples use Bash. On Windows, use WSL or the PowerShell substitutions below. The SQLite database is created on the first run.

### API

```bash
git clone https://github.com/ayush-patel1/incu_assign.git
cd incu_assign/backend
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export JWT_SECRET="$(python -c 'import secrets; print(secrets.token_hex(32))')"
python manage.py --seed
python -m uvicorn app:create_app --factory --reload
```

In PowerShell activate with `.\.venv\Scripts\Activate.ps1` and replace the export line with `$env:JWT_SECRET = python -c "import secrets; print(secrets.token_hex(32))"`. Keep this key private. Generating a new key invalidates existing tokens. Set `DB_PATH` to change the default file, `backend/eventra.db`. Seeding inserts six sample events with dates relative to the first seed. Repeating it skips existing codes.

### Web app

From the repository root in a second terminal, run

```bash
cd frontend
npm ci
npm run dev
```

Open [Eventra](http://127.0.0.1:5173), select **Explore events**, then **Create account**. Choose a show, book two tickets and check the total under **My bookings**. Cancel to restore the seats. Vite proxies requests under `/api/` to port 8000. [FastAPI docs](http://127.0.0.1:8000/docs) list the request schemas. For protected calls use the token from login in the Authorization header as `Bearer <token>`.

### Admin access

Register an account first. Stop the API with Ctrl+C, then run these commands in the same backend terminal, substituting the registered email.

```bash
python manage.py --admin organizer@example.org
python -m uvicorn app:create_app --factory --reload
```

Sign out and back in. Select **Manage** to create, edit, remove or add seats to an event. Admin promotion requires local database access. There are no default credentials.

![Upcoming events and filters](docs/catalog.jpg)

## How it works

- React, TypeScript and Tailwind render the single-page app. The hero uses a local looping video, a poster, a pause control and the browser's reduced-motion preference.
- FastAPI validates requests through Pydantic. SQLite stores accounts, events and bookings. Passwords are hashed with bcrypt. JWTs expire after eight hours and the browser keeps the token in session storage. Each protected request reads the user's role from the database.
- A write transaction starts before seat availability or cancellation status is checked. This serializes competing SQLite writes. A second cancellation cannot return seats twice. The admin form sends the original seat count in an If-Match header so changed inventory triggers a conflict.
- Amounts are stored as integer paise. Each booking captures its own total. A later price change leaves that total intact. Event times are stored in UTC and displayed in the browser's local time. Date filters use inclusive UTC calendar days.
- Removing an event hides it from discovery and preserves booking history and the unique event code. Existing bookings remain visible. The application does not send cancellation notifications or refunds.

| Access | Operations |
| --- | --- |
| Public | POST /api/auth/register, POST /api/auth/login |
| Signed in | GET /api/events, GET /api/events/search |
| Signed in | POST /api/events/{id}/book, GET /api/bookings/me |
| Booking owner | POST /api/bookings/{id}/cancel |
| Admin | POST /api/events, PUT or DELETE /api/events/{id}, POST /api/events/{id}/add-seats |

Search accepts name, venue, category, date_from, date_to, min_price and max_price. The booking body is `{"tickets":2}`. Adding seats uses `{"seats":50}`.

## Verify the project

Run from the repository root with the backend virtual environment active. Stop development servers before the browser test. The runner starts both servers, creates a disposable database and removes it afterward.

```bash
(cd backend && python -m pytest -v --cov=app --cov=models --cov=storage --cov-report=term-missing)
(cd frontend && npm run build)
python -m pip install playwright==1.62.0
python -m playwright install chromium
bash tests/run-browser.sh
```

Set SCREENSHOTS=1 to refresh the screenshots. The production build goes to frontend/dist. For hosting, serve that directory and reverse proxy /api/ to FastAPI on the same origin. SQLite needs a persistent writable volume. The single-writer design is intended for a small deployment.

## My AI Usage

OpenAI Codex in ChatGPT assisted throughout this assessment. It generated the backend and frontend implementation, wrote and ran tests, created the seed command, prepared the media loop, captured screenshots and wrote documentation. It also used the GitHub integration to publish commits. The initial co-author email from the assessment example linked to an unrelated GitHub account. The history was corrected to credit Codex while preserving the code.

AI made it quick to try concurrent requests and test an end-to-end booking flow. Running those tests mattered. For example, the first admin edit implementation could overwrite seats sold after a form opened. A failing test reproduced that case, and the fix checks availability inside the write transaction. The browser run also caught a proxy rule that intercepted a TypeScript module even though the production build passed. The coverage figure in the report describes executed Python statements and leaves browser behavior to separate checks.

The [session archive](prompts/) is pending the original transcript and privacy review.

## Media

The locally served video is a slow zoom on the concert photograph. Original Unsplash image sources are [music](https://images.unsplash.com/photo-1470229722913-7c0e2dbbafd3), [festival](https://images.unsplash.com/photo-1492684223066-81342ee5ff30), [theatre](https://images.unsplash.com/photo-1506157786151-b8491531f063), [sports](https://images.unsplash.com/photo-1461896836934-ffe607ba8211), [food](https://images.unsplash.com/photo-1511795409834-ef04bbd61622) and [community](https://images.unsplash.com/photo-1501386761578-eac5c94b800a). Event listings are fictional. Inter is bundled through Fontsource and icons come from Lucide.
