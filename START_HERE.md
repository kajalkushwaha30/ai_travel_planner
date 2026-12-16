# Start the AI Travel Planner

AI Travel Planner is the working web application for **AI Travel Planner Using Generative Artificial Intelligence**. It includes accounts, day-wise itineraries, budget calculations, packing lists, saved trips, revisions, weather, maps, a travel assistant, feedback and administration.

## Try it on Windows

1. Install Python 3.11 or later with **Add Python to PATH** enabled.
2. Extract the project ZIP completely.
3. Open the `ai_travel_planner` folder and double-click `install.bat`.
4. When installation completes, double-click `run_app.bat`.
5. Open [the application](http://127.0.0.1:5000). Keep the server running while using it.
6. Create an itinerary. Select **Save trip**, then create an account when asked.

The first setup uses SQLite and labelled demo planning so that no paid service is required to try the complete application. Demo itineraries use sample data and estimates, rather than an AI model. Weather and maps need internet.

## Enable the synopsis's live services

For **MySQL with Gemini**, follow [the numbered setup guide](docs/MYSQL_GEMINI_SETUP.md). It covers server installation, database creation, `.env`, model selection, checks and troubleshooting. The settings example is `config/mysql-gemini.env.example`.

For **Gemini**, set `AI_PROVIDER=gemini`, `GEMINI_API_KEY`, `GEMINI_MODEL` and `AI_MODE=live`. For OpenAI, use `AI_PROVIDER=openai`, `OPENAI_API_KEY` and `OPENAI_MODEL`. Restart the server after changing `.env`. The model must support the Chat Completions endpoint and JSON output. Keep the key private. The header will show **Live AI**.

For **administration**, double-click `create_admin.bat` and enter your own account details. Sign in with that account. No administrator account or password is included in the normal application.

## Project files

- `README.md`: detailed installation, service configuration, API routes and limitations.
- `docs/PROJECT_GUIDE.md`: architecture, DFDs, ER diagram, algorithms, screenshots and viva preparation.
- `travel_planner/`: Flask backend, database models, planner and frontend.
- `tests/`: backend, planner parity and optional browser workflow checks.
- `run_tests.bat`: run the backend tests.

Costs cover the group at the destination and exclude travel to/from it. They are estimates, not bookings or current price guarantees. A configured MySQL server and live AI key are needed to demonstrate those two services.
