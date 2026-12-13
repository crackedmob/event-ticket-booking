# Event Ticket Booking System

A full-stack event ticket booking app built test-first (TDD) for
Incubyte's "TDD Kata: Event Ticket Booking System". Admins manage
events; users search events, book tickets and cancel bookings.

  -----------------------------------------------------------------------
  Part                                Technology
  ----------------------------------- -----------------------------------
  Backend                             Python 3.12, FastAPI, SQLAlchemy 2,
                                      SQLite, Pydantic v2

  Auth                                JWT (PyJWT), bcrypt password
                                      hashing

  Frontend                            React 19, Vite, Tailwind CSS 4,
                                      React Router

  Tests                               pytest + pytest-cov (backend),
                                      Vitest + Testing Library (frontend)

  Lint                                ruff
  -----------------------------------------------------------------------

## What it does

**Everyone logged in** - Register and log in (JWT). Registration can
never create an admin. - See upcoming events, soonest first, and search
by name, venue, category, date range and price range (all filters
combine). - Book tickets: seats are reserved atomically, the total price
(price x tickets) is saved with the booking. - See my bookings and
cancel one (only the owner, only before the event starts; seats go back
exactly once).

**Admins only** - Create, edit and delete events, and add seats to an
event. - An event that has bookings (even cancelled ones) cannot be
deleted, so booking history stays intact.

### Business rules enforced

-   Event codes are unique, case-insensitively (`abc` and `ABC`
    collide).
-   Ticket price and seat counts can never be negative (checked in the
    API and by database constraints).
-   Seat and ticket counts must be whole numbers; bookings need at least
    1 ticket.
-   You cannot book more tickets than there are seats, book a sold-out
    event, or book or cancel an event that has started.
-   A booking cannot be cancelled twice.

### Error policy

  -----------------------------------------------------------------------
  Status                              Meaning
  ----------------------------------- -----------------------------------
  401                                 not logged in, or bad or expired
                                      token

  403                                 logged in but not allowed (not an
                                      admin, or not your booking)

  404                                 event or booking does not exist

  409                                 a business rule stopped the request
                                      (duplicate code, not enough seats,
                                      event started, already cancelled,
                                      event has bookings)

  422                                 invalid input
  -----------------------------------------------------------------------

## API

All routes except `register`, `login` and `health` need
`Authorization: Bearer <token>`. Interactive docs:
`http://localhost:8000/docs`.

  ------------------------------------------------------------------------------------------
  Method and path                     Who                     Purpose
  ----------------------------------- ----------------------- ------------------------------
  `GET /api/health`                   anyone                  health check

  `POST /api/auth/register`           anyone                  create a user account

  `POST /api/auth/login`              anyone                  returns
                                                              `{access_token, token_type}`

  `GET /api/auth/me`                  user                    the logged-in user

  `GET /api/events`                   user                    upcoming events

  `GET /api/events/search`            user                    upcoming events filtered by
                                                              `name`, `venue`, `category`,
                                                              `date_from`, `date_to`,
                                                              `price_min`, `price_max`

  `POST /api/events`                  admin                   create an event

  `PUT /api/events/{id}`              admin                   replace an event's details

  `DELETE /api/events/{id}`           admin                   delete an event (409 if it has
                                                              bookings)

  `POST /api/events/{id}/add-seats`   admin                   body `{"seats": n}`

  `POST /api/events/{id}/book`        user                    body `{"tickets": n}`

  `GET /api/bookings/me`              user                    my bookings, newest first

  `POST /api/bookings/{id}/cancel`    owner                   cancel my booking
  ------------------------------------------------------------------------------------------

## Project layout

    backend/
      app/
        api/            routes and shared dependencies (no business rules)
        services/       business rules (no HTTP)
        repositories/   database queries
        models/         SQLAlchemy tables
        schemas/        request and response shapes
        core/           settings and security (hashing, JWT)
        db/             engine, session, custom column types, table creation
        cli.py          create-admin command
      tests/            pytest suite
    frontend/
      src/
        api/            fetch client, token storage, endpoint functions
        auth/           auth context and route guards
        components/     navbar, event card, search filters
        pages/          login, register, events, my bookings, admin
    docs/               planning and implementation summaries
    prompts/            full AI chat history (link)

### Design decisions worth knowing

-   **Layers:** routes call services, services call repositories.
    Business rules never live in routes.
-   **No overselling:** taking seats is one statement,
    `UPDATE ... WHERE seats_available >= n`, so two buyers can never
    both get the last seat. Cancelling is also one conditional
    statement, so seats are returned once. Tests simulate two stale
    sessions to prove it.
-   **Money:** stored as whole cents and handled as `Decimal`, never
    floats.
-   **Time:** stored as UTC; the API requires time zones on event start
    times.
-   **Security:** no default JWT secret (the app will not start without
    one of 32+ bytes), tokens require `exp` and `sub`, bad credentials
    always give the same message, admins can only be created from the
    command line.
-   **No Alembic:** migrations were not required, so tables are created
    at startup with `create_all`.

## Setup (Windows CMD; works the same on macOS and Linux with the usual path changes)

Requirements: Python 3.12 and Node.js 20.19 or newer (or 22.12+).

### Backend

``` bat
cd backend
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
copy .env.example .env
```

Open `.env` and set `JWT_SECRET` to a random value of at least 32 bytes.
Generate one with:

``` bat
python -c "import secrets; print(secrets.token_hex(32))"
```

  -----------------------------------------------------------------------------------------------------
  Variable                        Required          Default                           Meaning
  ------------------------------- ----------------- --------------------------------- -----------------
  `JWT_SECRET`                    yes               none                              signing key for
                                                                                      tokens

  `DATABASE_URL`                  no                `sqlite:///./ticket_booking.db`   database location

  `ACCESS_TOKEN_EXPIRE_MINUTES`   no                `60`                              token lifetime
  -----------------------------------------------------------------------------------------------------

Create an admin (you are asked for the password, so it never ends up in
your shell history), then start the API:

``` bat
python -m app.cli create-admin --name "Admin" --email admin@example.com
uvicorn app.main:app --reload
```

The API runs at http://localhost:8000. Tables are created on startup.

### Frontend

``` bat
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The dev server proxies `/api` to the backend
on port 8000, so start the backend first.

## Tests

``` bat
cd backend
pytest
ruff check .
ruff format --check .

cd ..\frontend
npm test
```

### Test report

  Suite               Tests   Result
  ------------------- ------- --------------------------------
  Backend (pytest)    186     all passing, 99% line coverage
  Frontend (Vitest)   67      all passing

Backend coverage is 100% except two small branches in `event_service.py`
that handle two requests creating the same event code at the exact same
moment. Run `pytest` to see the current per-file coverage table.

Tests were written first. The git history shows red commits (new failing
tests) followed by green commits (the smallest code that passes them).
Refactors are separate commits.

## Screenshots

  ------------------- -----------------------------------------------------
  Login               ![Login](docs/screenshots/01-login.png)
  Register            ![Register](docs/screenshots/02-register.png)
  Events              ![Events](docs/screenshots/03-events.png)
  Search              ![Search](docs/screenshots/04-search.png)
  Booking             ![Booking](docs/screenshots/05-booking-form.png)
  My bookings         ![My bookings](docs/screenshots/06-my-bookings.png)
  Cancelled booking   ![Cancelled](docs/screenshots/07-cancelled.png)
  Admin               ![Admin](docs/screenshots/08-admin.png)
  ------------------- -----------------------------------------------------

## My AI Usage

**Tool:** Claude (Anthropic), used in a single continuous chat from
planning to finish. The full, unedited chat history is linked from the
`prompts/` folder.

**What Claude did** - Planned the work with me: milestones, tasks,
subtasks, and the technology choices with their trade-offs. - Wrote the
tests and the code for the backend and the frontend, as numbered red and
green steps. - Ran each step in a clean copy of the project before
handing it over: red steps had to fail, green steps had to pass, and
ruff had to be clean. It fixed what that found (key-length warnings, a
coverage gap, formatting, a wrong assertion). - Ran the finished app in
a real browser against the real backend to find integration problems,
and took the screenshots. - Kept a planning and implementation log
(`docs/`) of what was built and why.

**What I did** - Set the goals and made the decisions with Claude:
FastAPI and SQLite, no Alembic, dropping deployment to finish locally
first, the error policy (422, 404, 403, 409), blocking deletion of
events that have bookings, and meaningful commits over a fixed commit
count. - Created the repository, copied each step in, ran the tests,
committed, and pushed. - Checked the running application myself. - Every
commit that Claude helped with carries a `Co-authored-by` trailer.

**What I would say about it honestly** - Claude wrote most of the code.
My contribution was direction, decisions, review and checking, not
typing the implementation. - The red/green structure is real in the
history, but the steps were prepared in batches, not discovered one
failing test at a time. The refactors in the history are the ones that
actually happened (for example the shared test setup in the
authentication work); none were added for show. - Building this project
gave me a clearer understanding of how a full-stack application fits
together: the frontend calls API endpoints, the backend separates routes
from business logic and database access, and authentication controls
access to protected actions. I also learned why tests are useful beyond
checking whether something works: the booking tests helped make
important rules explicit, such as preventing overselling and restoring
seats only once when a booking is cancelled.

I reviewed the work step by step by copying the changes into my
repository, running the tests and production build, and checking the
application. I made the main design decisions about the business rules
and scope, rather than accepting every possible feature by default. I
did not independently write most of the implementation, so I still need
to deepen my understanding of parts of the code.

If I did this project again, I would spend more time implementing small
parts myself before asking for help, and make sure I can explain each
module and test without relying on the chat. I would also plan time
earlier for a fresh-clone setup check and documentation.

## Docs

-   `docs/01-claude-planning-summary.md` - the planning conversation:
    goals, decisions, stack.
-   `docs/02-backend-implementation-summary.md` - what each backend step
    built and why.
