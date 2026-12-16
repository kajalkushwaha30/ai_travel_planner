# AI Travel Planner Using Generative Artificial Intelligence

## Project overview

AI Travel Planner implements the travel-planning application described in Kajal Kushwaha's MCA synopsis. A traveller supplies a destination, dates, duration, group budget, traveller count, travel style and interests. The system produces a day-wise itinerary, calculates the destination expenses, suggests packing items and allows the traveller to save the plan.

The frontend uses HTML, CSS and JavaScript. Flask handles authentication, planning, storage and administration. SQLAlchemy supports MySQL, with SQLite supplied for an immediate local demonstration. The live planner integrates a configurable Generative AI provider; the default demonstration planner uses deterministic rules and is labelled accordingly.

This guide describes the implemented system. It is a technical companion for the project demonstration and report preparation, not a claim that a university has approved the final report format.

## Synopsis coverage

| Module | Working implementation |
| --- | --- |
| Registration and login | Account creation, hashed passwords, sign-in, sign-out, protected account sessions |
| Travel input | Six destinations, dates, 1-14 days, 1-12 travellers, group budget, travel style, interests and optional preferences |
| AI itinerary generation | Server-side provider integration with validated JSON, and an explicit offline demonstration mode |
| Budget planner | Accommodation, food, transport, activities and other expenses; visible budget feasibility |
| Recommendations | Places selected from destination data using the traveller's interests |
| Packing list | Destination-, activity- and duration-based essentials with a persistent checklist |
| Trip management | Save, search, view, delete, export, print, revise and inspect historical versions |
| Weather and maps | Open-Meteo forecast retrieval and OpenStreetMap destination overview |
| Travel assistant | Conversation stored against a saved trip; live AI or labelled rules in demo mode |
| Feedback | A rating and comment for a saved trip, editable by its owner |
| Administration | Users, destination descriptions and sample costs, saved trips and feedback |

## System architecture

```mermaid
flowchart TB
    Traveller[Traveller browser] --> UI[HTML CSS JavaScript]
    UI -->|JSON requests and session cookie| API[Flask API]
    API --> Auth[Authentication and access checks]
    API --> Planner[Planning and independent validation]
    API --> Storage[SQLAlchemy models]
    Storage --> Database[(MySQL or local SQLite)]
    Planner -->|Live mode| Provider[Generative AI API]
    Planner -->|Demo mode| Catalogue[Destination catalogue and rules]
    API --> Weather[Open-Meteo weather API]
    UI --> Map[OpenStreetMap embed]
    API -->|Validated plan and calculated costs| UI
```

Browser requests carry an account session and, for mutations, a CSRF token. The browser does not receive the provider API key. The backend computes expenses rather than trusting AI-supplied totals. Generated drafts are signed and expire after two hours.

## Data flow diagrams

### Level 0

```mermaid
flowchart LR
    User[Traveller] -->|Travel details and questions| System((Travel planner))
    System -->|Itinerary budget packing and answers| User
    Admin[Administrator] -->|Catalogue and account changes| System
    System -->|Users trips and feedback| Admin
    System -->|Structured prompt| AI[AI provider]
    AI -->|Generated JSON| System
    Weather[Weather provider] -->|Forecast| System
```

### Level 1

```mermaid
flowchart LR
    U[Traveller] --> A((1 Authenticate))
    A <--> D1[(User)]
    U --> B((2 Validate travel inputs))
    B --> C((3 Generate itinerary))
    D2[(Destination)] --> C
    AI[AI provider or demo rules] <--> C
    C --> V((4 Validate and calculate costs))
    V --> U
    U --> S((5 Save and revise))
    V --> S
    S <--> D3[(Trip and ItineraryVersion)]
    U --> Q((6 Chat and feedback))
    D3 --> Q
    Q <--> D4[(ChatMessage and Feedback)]
    Q --> U
```

### Level 2 itinerary generation

```mermaid
flowchart TD
    Input[Travel requirements] --> Validate[Validate ranges dates destination and interests]
    Validate --> Mode{Planning mode}
    Mode -->|Demo| Rank[Rank places by matching interests]
    Rank --> Schedule[Assign activity slots and sample costs]
    Mode -->|Live| Prompt[Build prompt with catalogue and JSON example]
    Prompt --> AI[Call configured AI service]
    AI --> Check[Check day count times places packing and costs]
    Schedule --> Check
    Check --> Totals[Calculate group budget using decimals]
    Totals --> Status{Within budget}
    Status -->|Yes| Draft[Return plan and signed draft]
    Status -->|Demo exceeds budget| Economy[Try economy sample costs]
    Economy --> Feasibility[Recalculate and mark feasibility]
    Feasibility --> Draft
    Status -->|Live invalid| Repair[Allow one repair request then reject if still invalid]
```

## Database design

```mermaid
erDiagram
    USER ||--o{ TRIP : creates
    DESTINATION ||--o{ TRIP : contains
    TRIP ||--|{ ITINERARY_VERSION : retains
    TRIP ||--o{ CHAT_MESSAGE : contains
    USER ||--o{ FEEDBACK : submits
    TRIP ||--o{ FEEDBACK : receives
    USER {
        int id PK
        string name
        string email UK
        string password_hash
        string role
        boolean active
        datetime created_at
    }
    DESTINATION {
        int id PK
        string name UK
        string country
        float latitude
        float longitude
        text description
        json data
    }
    TRIP {
        int id PK
        int user_id FK
        int destination_id FK
        string title
        json requirements
        decimal budget
        string status
        datetime created_at
        datetime updated_at
    }
    ITINERARY_VERSION {
        int id PK
        int trip_id FK
        int number
        json plan
        datetime created_at
    }
    CHAT_MESSAGE {
        int id PK
        int trip_id FK
        string role
        text content
        datetime created_at
    }
    FEEDBACK {
        int id PK
        int user_id FK
        int trip_id FK
        int rating
        text comment
        datetime created_at
    }
```

Email and destination names are unique. Each trip/version pair is unique, and each user/trip pair has at most one feedback record. The implementation adds itinerary versions and chat messages to the synopsis's core entities so that revisions and conversations are retained separately. Phone numbers are not collected in this version.

`database_schema.sql` contains the MySQL table definitions. The README provides the database creation and connection steps. Use a dedicated database account and keep the connection string in `.env`.

## Planning algorithm

### Demonstration mode

For each place, the planner counts tags shared with the requested interests. It sorts by this score, preserving catalogue order for ties, then selects up to two unused places per day. Suggested activity slots are 09:00-11:00 and 14:00-16:00. Once catalogue places are exhausted, remaining days use flexible exploration or rest.

Accommodation assumes two people per room and one fewer overnight stay than trip days. For group size `n`, duration `d`, and illustrative room rate `r`:

```text
rooms = ceil(n / 2)
accommodation = rooms * r * (d - 1)
food = daily food estimate * n * d
transport = daily local transport estimate * n * d
activities = sum(sample entry cost * n)
other = 100 * n * d
total = accommodation + food + transport + activities + other
remaining = group budget - total
```

The planner first tries standard sample costs. When the result exceeds the budget, it tries economy sample costs. An economy plan that still exceeds the budget is shown as infeasible; the system does not reduce costs to zero to make a plan appear affordable.

These are illustrative estimates, not current ticket, food, transport or accommodation prices. Travel to and from the destination is excluded.

### Live Generative AI mode

The backend builds a prompt containing travel requirements, allowed places and an example JSON structure. The provider returns a plan. Independent validation checks exact day count, consecutive day numbers, times and non-overlapping activities, permitted place identifiers, text lengths, packing items and finite nonnegative costs.

The provider can be Gemini (`AI_PROVIDER=gemini`) or OpenAI (`AI_PROVIDER=openai`). Gemini uses `GEMINI_API_KEY` and `GEMINI_MODEL`, with requests sent to Google's compatibility endpoint. The [MySQL and Gemini setup guide](MYSQL_GEMINI_SETUP.md) covers database settings, key/model selection and connection tests.

Python calculates the actual totals using `Decimal`. Invalid or over-budget results receive one correction attempt. A continued validation failure or provider failure is returned as an error. It does not silently switch to demonstration mode.

### Complexity

If a destination contains `p` places and the trip lasts `d` days, sorting takes `O(p log p)` and the current demonstration scheduling loop takes `O(d * p)`. Validation scales with the returned activities and days. Database queries use account/trip identifiers and indexed ownership columns.

## API and security

The main routes are documented in the README. Passwords use Werkzeug password hashes. Session cookies are HTTP-only with SameSite protection. Mutating routes require a CSRF header. Trip routes check the authenticated owner's identifier, and administrator routes check the account role. Rate limits reduce repeated authentication, generation and chat requests in one server process.

Signed drafts prevent a browser from modifying generated costs before saving. Account and database records are not included in the downloadable archive. `.env` and `instance/` must remain private. An internet deployment requires HTTPS, secure cookies, a strong server secret and a shared rate limiter for multiple processes.

## Demonstration sequence

1. Start the server and explain that the default configuration is a deterministic demonstration.
2. Enter Jaipur, three days, two travellers, Culture and Food, and a group budget of INR 15,000.
3. Generate the itinerary and explain its activity choices and sample expense categories.
4. Create an account, save the trip and revisit it from My trips.
5. Open Budget and show the calculated total, remaining balance and room assumptions.
6. Check items in Packing list, switch tabs and show that the checked items persist on the device.
7. Ask the assistant a budget question, compare a lower-cost revision and accept it.
8. Show both itinerary versions and explain why earlier plans are retained.
9. Submit feedback and export the itinerary as JSON. Use Print to produce a paper copy or browser PDF.
10. Sign in with an administrator account created using `create_admin.bat` and show the protected administration screen.
11. Explain live AI and MySQL configuration. Demonstrate those services only after configuring and testing your own connections.

## Testing and results

The backend test suite verifies authentication, password hashing, CSRF, input validation, destination coverage, totals, budget infeasibility, signed drafts, ownership, deletion, revisions, chat, feedback, administrator controls, provider validation and weather failures. Frontend planning tests compare 216 destination/duration/group/budget combinations against expected results.

The browser suite starts a separate server with a temporary database. It verifies the real UI account and trip workflow, form retention, photos, icons, checklist focus and persistence, chat, accepted revisions, historical versions, weather unavailability, feedback, saved-trip search, JSON download, administration and photo attribution. It checks layouts at 320, 390, 768, 1280 and 1440 pixels and captures screenshots.

| Check | Command |
| --- | --- |
| Backend tests | `python -m pytest -q` |
| Planner parity | `node tests/frontend.test.cjs` |
| Browser workflows | `node tests/browser.e2e.cjs` with Playwright installed |

The verified browser environment uses Windows and Chrome. Browser automation is optional for running the application. Live MySQL connectivity and a paid AI provider call require your own service configuration and have not been verified by these tests. Weather failure handling is tested; a live external forecast is not required for the suite.

## Screenshots

Screenshots use an isolated test account and illustrative trip data. They show the current implementation, rather than design mockups.

![Desktop trip planner](screenshots/planner-desktop.png)

![Day-wise itinerary](screenshots/itinerary-desktop.png)

![Budget breakdown](screenshots/budget-desktop.png)

![Mobile packing list](screenshots/packing-mobile.png)

![Administrator dashboard](screenshots/admin-desktop.png)

![Mobile trip planner](screenshots/planner-mobile.png)

## Limitations and future work

The starter catalogue supports Jaipur, Udaipur, Goa, Varanasi, Manali and Prayagraj. It does not include reservations, payments, current hotel quotes, verified opening hours, route optimization, password reset, email verification or multi-destination travel. Demo planning does not interpret free-text preferences. Maps require internet, and forecasts are only available within the external provider's forecast window.

Future work can add a larger verified catalogue, live pricing, transport-aware scheduling, accessibility data, multi-destination trips, email verification, shared deployment rate limits, schema migrations and deployment monitoring. These features should be evaluated and tested before being claimed as completed.

## Viva questions

**Where is Generative AI used?** In live mode the server sends a structured prompt to the configured provider for itineraries, packing suggestions and assistant answers. Demo mode uses rules and sample data, without an AI model.

**Why validate AI output?** Generated JSON can contain invalid times, unsupported places, missing days or unreliable costs. The application checks the structure and recalculates the totals before displaying or saving a plan.

**Why use MySQL with SQLAlchemy?** MySQL satisfies the proposed database stack. SQLAlchemy maps the same application models to MySQL and SQLite, making local demonstrations simpler without maintaining separate business logic.

**How are costs calculated?** Individual categories are accumulated with decimal arithmetic. Group size, rooms, overnight stays and activity entries contribute to the estimate. The AI's claimed total is not trusted.

**How are trips protected?** A signed-in account may access only its own trips. Separate administrator routes enforce the administrator role. Password hashes, cookie settings, CSRF and signed drafts provide additional protection.

**Can the itinerary guarantee a feasible real trip?** No. The validator establishes structural and budget consistency against estimates. Opening times, actual prices, accessibility and geographic travel times still need confirmation.

## References and image attribution

- [Flask documentation](https://flask.palletsprojects.com/en/stable/)
- [Flask-SQLAlchemy documentation](https://flask-sqlalchemy.palletsprojects.com/en/stable/)
- [SQLAlchemy documentation](https://docs.sqlalchemy.org/)
- [OpenAI Chat Completions API](https://developers.openai.com/api/reference/resources/chat)
- [Open-Meteo forecast documentation](https://open-meteo.com/en/docs)
- [OpenStreetMap attribution](https://www.openstreetmap.org/copyright)
- [Lucide icons](https://lucide.dev/)

Destination photographs are from Wikimedia Commons. The interface's Photo credits dialog and `travel_planner/static/images/credits.json` retain the photographer, source, license and thumbnail/crop information. Icon license text is bundled in `travel_planner/static/vendor/LUCIDE-LICENSE`.
