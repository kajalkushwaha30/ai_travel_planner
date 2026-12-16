# Set up MySQL and Gemini for AI Travel Planner

First verify MySQL storage using demo planning, then enable Gemini. Keep your existing `.env` settings for reference before editing them. Switching databases does not erase the SQLite file or automatically copy its accounts and trips to MySQL.

## Step 1 Update the project dependencies

Open PowerShell in the project folder:

```powershell
cd D:\Freelance\ai_travel_planner
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Use your own folder path if you extracted the project elsewhere. If `.venv` is missing, run `install.bat` first. If `.env` is missing, copy `.env.example` to `.env`. Do not replace an already configured `.env` blindly.

The requirements include `PyMySQL[rsa]` for MySQL's `sha256_password` and `caching_sha2_password` authentication. See [PyMySQL installation](https://pymysql.readthedocs.io/en/latest/user/installation.html).

## Step 2 Install and start MySQL Server

**MySQL Workbench is the graphical client; you also need a running MySQL Server.** If Workbench can already connect to a local server, continue to Step 3.

Otherwise, install MySQL Community Server 8.4 using its Windows MSI and run MySQL Configurator. Configure a local development server, port `3306`, an administrator password and a Windows service. The service may be named `MySQL84`; use the name you configured. Follow MySQL's [Windows installation guide](https://dev.mysql.com/doc/refman/8.4/en/windows-installation.html).

Open **Services** from the Start menu and check that the MySQL service is running. In Workbench, open a connection using host `localhost`, port `3306` and your administrator account. Open its SQL editor.

## Step 3 Create the database and application account

Run this SQL after replacing the password placeholder with your own password:

```sql
CREATE DATABASE IF NOT EXISTS travel_planner
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'travel_user'@'localhost'
  IDENTIFIED BY 'REPLACE_WITH_YOUR_DATABASE_PASSWORD';
GRANT ALL PRIVILEGES ON travel_planner.* TO 'travel_user'@'localhost';
```

If that account already exists, omit `CREATE USER`. To intentionally change its password, use:

```sql
ALTER USER 'travel_user'@'localhost'
  IDENTIFIED BY 'REPLACE_WITH_YOUR_DATABASE_PASSWORD';
```

Use this dedicated account for the application. Do not drop an existing database to fix an account error. See MySQL's [account and privilege documentation](https://dev.mysql.com/doc/refman/8.4/en/creating-accounts.html).

## Step 4 Configure the application's MySQL settings

Stop the running app with `Ctrl+C` in its server terminal. In the project-root `.env`, add or update these settings. Each variable should appear only once:

```dotenv
DB_BACKEND=mysql
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_DATABASE=travel_planner
MYSQL_USER=travel_user
MYSQL_PASSWORD="REPLACE_WITH_YOUR_DATABASE_PASSWORD"
AI_MODE=demo
AI_PROVIDER=gemini
GEMINI_API_KEY=
GEMINI_MODEL=
```

Use the exact database password from Step 3. `MYSQL_PASSWORD` is a plain password, not a URL-encoded password. Characters such as `@`, `/`, `#` and `%` are handled when the application constructs the connection URL. Keep the value quoted in `.env`, especially if it contains `#` or spaces. Quotes and backslashes in a password must follow python-dotenv's escaping rules.

With `DB_BACKEND=mysql`, the app uses `MYSQL_*` and ignores any old `DATABASE_URL`. The legacy option remains `DB_BACKEND=auto` with a complete `DATABASE_URL`, which requires URL-encoded credentials. A settings example is included at `config/mysql-gemini.env.example`.

## Step 5 Check MySQL and initialize the tables

Run:

```powershell
.\.venv\Scripts\python.exe check_setup.py --database
```

Expected: `Database connection successful (mysql).` A fresh database will also show that its tables are not initialized. Create the tables and starter destinations:

```powershell
.\.venv\Scripts\python.exe -m flask --app run:app init-db
.\.venv\Scripts\python.exe check_setup.py --database
```

The checker should now report all six application tables. In Workbench, refresh Schemas and run:

```sql
USE travel_planner;
SHOW TABLES;
SELECT COUNT(*) AS destination_count FROM destination;
```

The tables are `user`, `destination`, `trip`, `itinerary_version`, `chat_message` and `feedback`. A fresh initializer inserts six destinations. There is no need to import `database_schema.sql` when using the initializer.

## Step 6 Verify saved trips in MySQL

Start the application:

```powershell
.\.venv\Scripts\python.exe run.py
```

Open [the local app](http://127.0.0.1:5000), register an account, generate a demo itinerary and save it. Previous SQLite accounts will not appear automatically in MySQL. In Workbench, check the new rows:

```sql
SELECT id, name, email FROM `user`;
SELECT id, user_id, title, status FROM trip;
SELECT trip_id, number FROM itinerary_version;
```

To create an administrator in this database, run `create_admin.bat` with the same `.env` configured. Database storage is now tested independently of AI.

## Step 7 Add your Gemini API key

Use your Gemini Developer API key from [Google AI Studio](https://aistudio.google.com/api-keys). This adapter uses an API key, not a Vertex AI service-account file. Google's [key guide](https://ai.google.dev/gemini-api/docs/api-key) explains creation and access.

Stop the app, then update `.env`:

```dotenv
AI_PROVIDER=gemini
GEMINI_API_KEY=REPLACE_WITH_YOUR_GEMINI_API_KEY
```

Keep the actual key in `.env`, not in JavaScript or a shared example file. The Flask backend calls Google's documented [OpenAI-compatible endpoint](https://ai.google.dev/gemini-api/docs/openai) using `requests`. You do not need an OpenAI key or the `google-genai` package for this adapter.

## Step 8 Select an available text model

List model IDs available to your key:

```powershell
.\.venv\Scripts\python.exe check_setup.py --list-models
```

Choose a text-generation model with JSON output support using the response and Google's [model documentation](https://ai.google.dev/gemini-api/docs/models). Do not select an image, audio, embedding or Live API model. Model availability can differ between projects and change over time.

Update `.env` with the actual selected ID:

```dotenv
GEMINI_MODEL=REPLACE_WITH_YOUR_AVAILABLE_TEXT_MODEL_ID
AI_MODE=live
```

Replace the placeholder. The adapter accepts IDs with or without `models/`. No model ID is hardcoded into the app.

## Step 9 Test Gemini and restart

Run a small live request:

```powershell
.\.venv\Scripts\python.exe check_setup.py --ai
```

This makes one real request; provider quota or charges apply. Expected: `Live AI connection and JSON output successful (gemini).`

Restart the application:

```powershell
.\.venv\Scripts\python.exe run.py
```

The header should show **Live AI**. Generate a new itinerary, save it, and ask the assistant a question. Existing demo trips remain demo trips until you generate a new plan. Gemini supplies live itineraries and answers; MySQL stores accounts, saved trips, versions, messages and feedback.

The server validates output and recalculates costs. It allows one correction attempt for an invalid or over-budget itinerary. Provider failures remain visible and do not silently become demo results.

## Troubleshooting

| Problem | Check |
| --- | --- |
| Workbench installed but no server connection | Install/configure MySQL Server and start its service. |
| Database connection failed | Service status, host, port, database existence, account password and grants. |
| Cryptography dependency required | Repeat the dependency update in Step 1. |
| Old accounts missing | Register in MySQL; switching does not migrate SQLite data. |
| Missing Gemini settings | Add `GEMINI_API_KEY` and `GEMINI_MODEL` to the project-root `.env`. |
| Gemini access denied | API key validity, selected provider and model permissions. |
| Model not found | Run `--list-models` and check the current model documentation. |
| Quota or rate limit reached | Check that API project's quota/billing; wait if temporary. |
| AI timed out | Retry or choose another supported text model. |
| Invalid AI output or budget rejection | Retry with a realistic group budget or another supported model. |
| Header still shows Demo mode | Set `AI_MODE=live`, stop the old server and restart it. |
| Port 5000 busy | Set `$env:PORT='5050'` before `run.py`; open port 5050. |

Run `check_setup.py` without flags to display the database backend, AI mode and provider. The checker does not print passwords or API keys.
