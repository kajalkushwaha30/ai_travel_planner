# AI Travel Planner

A working implementation of **AI Travel Planner Using Generative Artificial Intelligence**, based on Kajal Kushwaha's MCA synopsis. The project contains an HTML/CSS/JavaScript interface, a Python Flask backend, SQLAlchemy database models supporting MySQL, and an optional live Generative AI adapter.

Start with [START_HERE.md](START_HERE.md). The [project guide](docs/PROJECT_GUIDE.md) includes architecture, three DFD levels, an ER diagram, algorithms, the demonstration sequence, screenshots and viva questions. The interface includes licensed destination photographs, responsive layouts, retained form entries, editable trip details, saved-trip search and a persistent packing checklist.

For **MySQL with Gemini**, follow the [step-by-step setup guide](docs/MYSQL_GEMINI_SETUP.md). Use `config/mysql-gemini.env.example` for settings and `check_setup.py` to test the database, list model IDs or test live AI JSON output. Your existing `.env` is not overwritten by an update.

## Run on Windows

1. Install Python 3.11 or later. Enable **Add Python to PATH** during installation.
2. Extract this entire folder. Do not run the scripts from inside the ZIP.
3. Double-click **install.bat**. Internet access is needed to download Python dependencies. The installer creates a virtual environment, copies `.env.example` to `.env` if needed, initializes SQLite, and loads six sample destinations.
4. Double-click **run_app.bat**. Keep its terminal window open.
5. Open **http://127.0.0.1:5000**. If the browser opens before the server finishes starting, refresh it.
6. Click **Sign in**, then **Create an account**. Use your own email and a password of at least eight characters. Email verification is not implemented.
7. Generate an itinerary, review its costs, save it, try the assistant, compare a revision, and accept it to add a version.

The default mode is an offline **demonstration planner**, not an AI model. Account management, storage, budget validation, revisions and feedback work without an AI key. Weather and online maps need internet access.

## Run on Linux or macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python -m flask --app run:app init-db
python run.py
```

## Use MySQL as required by the synopsis

SQLite is provided only to simplify the first demonstration. For the synopsis's database configuration:

1. Install and start MySQL 8.x.
2. Create a database and a dedicated account in MySQL Workbench or the MySQL console:

```sql
CREATE DATABASE travel_planner CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'travel_user'@'localhost' IDENTIFIED BY 'CHOOSE_YOUR_OWN_STRONG_PASSWORD';
GRANT ALL PRIVILEGES ON travel_planner.* TO 'travel_user'@'localhost';
```

3. Set the following in `.env`, replacing the password. URL-encode special characters in the password when constructing the connection URL.

```dotenv
DATABASE_URL=mysql+pymysql://travel_user:URL_ENCODED_PASSWORD@localhost:3306/travel_planner?charset=utf8mb4
```

4. Stop and restart the application. The tables and sample destinations are created in MySQL. Alternatively run `python -m flask --app run:app init-db` from the virtual environment.
5. Register new accounts in the MySQL instance. SQLite data is not automatically migrated.

`database_schema.sql` is generated from the application models for inspection or manual schema creation. The app's initializer inserts the starter destination catalogue. Do not run both manual table creation and an unrelated schema migration.

## Enable real Generative AI

1. Obtain your own API key and select a model supported by your provider. A ChatGPT subscription is not an API key and does not include API usage credit.
2. Edit `.env`:

```dotenv
AI_MODE=live
AI_PROVIDER=openai
OPENAI_API_KEY=YOUR_KEY
OPENAI_MODEL=YOUR_SUPPORTED_MODEL_ID
OPENAI_BASE_URL=https://api.openai.com/v1
```

3. Restart the server. The header changes to **Live AI**.
4. Generate a plan. Live mode calls the provider's Chat Completions endpoint using JSON output. The configured model must support `response_format: {"type":"json_object"}` and that endpoint. Compatible providers can use their own base URL; compatibility is not guaranteed.

Gemini has built-in configuration: set `AI_PROVIDER=gemini`, `GEMINI_API_KEY`, `GEMINI_MODEL` and `AI_MODE=live`. Its requests use Google's compatibility endpoint automatically. See the setup guide for model selection and connection checks. Gemini mode does not read `OPENAI_API_KEY` or `OPENAI_MODEL`.

The key stays on the backend. It is never returned to the browser or stored in the ZIP. API charges depend on the selected provider/model. Live requests are validated independently and receive at most one repair attempt for invalid itinerary content. Provider timeouts or configuration failures show an error; they do not silently produce a demo plan.

Generation sends the travel requirements, destination catalogue and optional prior itinerary to the provider. Chat sends the saved itinerary and up to eight recent messages. Avoid entering sensitive information into free-text preferences or chat.

## Administrator setup

Run **create_admin.bat**, or:

```bash
python -m flask --app run:app create-admin
```

Enter a new email, name and password when prompted. There is no built-in administrator password. Sign in with that account to access **Administration**. The dashboard supports account activation/deactivation, destination description and sample room-cost editing, trip deletion, and feedback review.

Destination names and attraction catalogues are deliberately fixed in this first version. To introduce new destinations, extend `travel_planner/static/destinations.json`, retaining its schema, then restart to insert the new records. Existing database catalogue edits are preserved rather than overwritten on startup.

## Project modules

| Synopsis module | Implementation |
| --- | --- |
| Registration and login | Password hashes, cookie sessions, CSRF checks, account isolation |
| Travel input | Destination, dates, duration, budget, travellers, type, interests and preferences |
| AI itinerary generation | Configurable live API adapter; explicitly labelled deterministic demo mode |
| Budget planner | Whole-group category totals calculated using decimal arithmetic in Python |
| Recommendations | Interest-matched suggestions from the destination catalogue |
| Packing list | Trip/activity-specific suggestions with a browser-local checklist |
| Trip management | Save, view, delete, export, print and retain itinerary versions |
| Weather and maps | Open-Meteo forecasts and OpenStreetMap destination overview; attraction map-search links |
| Travel chatbot | Live AI conversation; rule-based budget/packing answers in demo mode |
| Feedback | One editable rating/comment per user and trip |
| Administration | Protected users/trips/destinations/feedback dashboard |

## Planning methodology

1. Validate the user's input and restrict the request to a supported destination.
2. Supply a destination catalogue and the requested response structure to the AI, or run the deterministic demo planner.
3. Check response types, exact day count, consecutive day numbers, activity time format and non-overlap, allowed place IDs, packing data and nonnegative finite costs.
4. Calculate category totals and overall group expense in Python. The AI's claimed totals are never authoritative.
5. In live mode, request a corrected response once if validation fails; reject the result if it remains invalid or over budget.
6. In demo mode, try standard sample costs, then economy costs. If the economy plan still exceeds the budget, return it as **infeasible**, with the amount over budget visible. This is not a claim of real-world minimum cost.
7. Sign generated drafts with an expiring server signature. Save only an accepted signed draft to the current account.
8. Generate revisions as separate drafts. Accepting a revision saves an additional version without deleting earlier ones.

Budget is INR for the **entire group at the destination**. It excludes travel to/from the destination. Accommodation uses two travellers per room and `days - 1` nights. Food, local transport, activities and other expenses are included. Sample costs are illustrative constants; no current prices, opening hours, geographic travel times or availability are verified.

## Database design

Tables: `user`, `destination`, `trip`, `itinerary_version`, `chat_message`, `feedback`.

- User → Trip: one to many.
- Destination → Trip: one to many.
- Trip → ItineraryVersion: one to many, with unique version numbers per trip.
- Trip → ChatMessage: one to many.
- User/Trip → Feedback: one feedback record per user/trip pair.

Itineraries and requirements are JSON. The stated budget is a fixed-precision decimal column. Account passwords are stored as Werkzeug password hashes.

## Key API routes

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/session` | Account state, mode and CSRF token |
| POST | `/api/register`, `/api/login`, `/api/logout` | Account sessions |
| GET | `/api/destinations` | Supported destination catalogue |
| POST | `/api/generate` | Validated itinerary and signed draft |
| GET/POST | `/api/trips` | List/save the current user's trips |
| GET/PATCH/DELETE | `/api/trips/<id>` | View, accept revision, delete |
| POST | `/api/trips/<id>/revise` | Prepare an uncommitted revision |
| GET/POST | `/api/trips/<id>/chat` | Conversation history and response |
| POST | `/api/trips/<id>/feedback` | Save or update feedback |
| GET | `/api/weather` | Available forecast or a clear unavailability message |
| GET | `/api/admin` | Administrator dashboard data |
| PATCH | `/api/admin/users/<id>` | Activate/deactivate a non-admin account |
| PATCH | `/api/admin/destinations/<name>` | Edit description/sample room costs |
| DELETE | `/api/admin/trips/<id>` | Delete a trip and its dependent records |

Mutating API calls require the `X-CSRF-Token` obtained from `/api/session`. Signed drafts expire after two hours. Weather can cover only dates within the provider's forecast window, up to 16 days from today, and may return a partial trip forecast.

## Testing

Run **run_tests.bat**, or `python -m pytest -q` with the virtual environment active. The tests exercise authentication, CSRF, ownership, validation, all six destinations, totals, budget infeasibility, signed drafts, version history, chat, feedback, administration and weather failures. Live AI responses are mocked to test repair and rejection without consuming API credits.

For frontend/planner parity, run `node tests/frontend.test.cjs` if Node.js is installed. Node is optional for running the application itself. Optional browser checks use `node tests/browser.e2e.cjs` with the Playwright package and Chrome installed. Install Playwright separately with `npm install --no-save playwright` for that check. The test launches an isolated temporary database and removes it afterward; it does not create accounts in your normal application database.

Verification on Windows: 71 backend tests and 216 frontend/backend planning cases pass. The backend suite includes Gemini endpoint/configuration checks and MySQL URL/password handling. Provider responses are mocked for these tests. The Chrome workflow verifies registration, save, budget, packing focus/persistence, chat, revisions, history, weather fallback, feedback, saved-trip search, export, administration and photo credits. Desktop/mobile screenshots were inspected and layouts were checked at 320, 390, 768, 1280 and 1440 pixels. The backend tests use SQLite. A live MySQL server and a live AI provider call were not available for end-to-end verification; run those checks after configuring your own services.

## Local application and browser demo

Run the Flask project for the complete account, database and administration workflow. Only packing checkmarks remain browser-local; saved trips, versions, feedback and chat are stored in the configured database. The frontend can also operate without a Flask API as a browser demonstration, but that mode has browser storage and no server accounts, live AI or administrator controls. The delivered project is the local Flask application.

## Deployment and limits

`run.py` serves the app with Waitress on localhost. For an internet deployment, place it behind an HTTPS reverse proxy, bind it appropriately, set `COOKIE_SECURE=true`, and provide a strong `SECRET_KEY` through the deployment environment. If no key is supplied for local use, a random key is persisted in `instance/.session-key`. Back up the database; do not publish `.env`, `instance/`, or local account data.

The default port is 5000. To use a different port in PowerShell, run `$env:PORT='5050'` followed by `.\.venv\Scripts\python.exe run.py`, then open `http://127.0.0.1:5050`.

## Assets and packaging

Photographs are bundled locally, so the interface does not need an external image service. Source and license details are available through Photo credits and `travel_planner/static/images/credits.json`. Lucide icons and their license are bundled in `travel_planner/static/vendor/`.

To create a clean source archive, run `powershell -ExecutionPolicy Bypass -File scripts/package-project.ps1`. The packager excludes `.env`, local databases, session keys, virtual environments, test caches, node_modules and internal QA files. It includes source code, setup scripts, the MySQL schema, tests, documentation, screenshots and licensed images.

This is an academic project implementation. Password reset, verified email delivery, reservations/payments, live hotel pricing, optimized routing, multi-destination itineraries and production monitoring are not implemented. The in-memory request limiter is suitable for a single process; a multi-worker deployment needs a shared limiter and explicit schema migrations. Attraction existence and route feasibility are not fully established by catalogue membership or AI validation. Forecast availability depends on the external service.

## References for implementation

- Flask: https://flask.palletsprojects.com/en/stable/
- Flask security: https://flask.palletsprojects.com/en/stable/web-security/
- Flask-SQLAlchemy: https://flask-sqlalchemy.palletsprojects.com/en/stable/quickstart/
- OpenAI API: https://developers.openai.com/api/reference/resources/chat
- Open-Meteo: https://open-meteo.com/en/docs
- OpenStreetMap: https://www.openstreetmap.org/copyright
