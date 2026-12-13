# Backend implementation summary (M0 to M4)

Every feature was built test-first: a **red** step adds failing tests, the next **green** step adds the
smallest code that passes them. Steps are numbered in commit order. Final state: 186 tests, 99% coverage, ruff clean.

| Milestone | Steps | What was built | Main decisions and why |
|---|---|---|---|
| M0 Setup | repo root | Folders, README skeleton, `.gitignore`, commit template with the AI `Co-authored-by` trailer | Raw chat history goes in `prompts/`, summaries in `docs/`; `.env` is ignored, only `.env.example` is committed |
| M1 Foundation | 1-7 | FastAPI app factory, `GET /api/health`, settings from environment, SQLAlchemy engine and session on SQLite | App factory keeps tests independent; no default JWT secret so the app cannot start with a guessable key; SQLite foreign keys switched on explicitly |
| M2 Auth | 8-23 | User model, register, login (JWT), `GET /api/auth/me`, admin guard, `create-admin` command | bcrypt with a 72-byte check; JWT secret of 32+ bytes, `exp` and `sub` required, `alg: none` rejected; bad credentials always give the same 401; registration can never create an admin; tables created at startup (no Alembic, migrations were not required) |
| M3 Events | 24-33 | Event model; admin create, update, delete, add-seats; upcoming list and search for any user | Money stored as whole cents and returned as `Decimal`; CHECK constraints keep seats and price non-negative; event codes trimmed and upper-cased; add-seats is one atomic `UPDATE`; search filters combine, only events that have not started are returned |
| M4 Bookings | 34-43 | Booking model; book, my bookings, cancel; block deleting an event that has bookings | Seats are taken with one conditional `UPDATE ... WHERE seats_available >= n`, so the last seat can never be sold twice; price is saved on the booking; owner-only cancel; seats returned exactly once; started events cannot be booked or cancelled |

## Error policy

Invalid input 422, not logged in 401, not allowed 403, not found 404, any business-rule conflict 409
(duplicate event code, not enough seats, event already started, already cancelled, event has bookings).

## Layers

`api/` (routes, no rules) calls `services/` (business rules, no HTTP) which call `repositories/` (queries).
`models/` are tables, `schemas/` are request and response shapes, `core/` is config and security.

## AI contribution

Claude wrote every test and every line of code for M1 to M4, verified each red then green step in a clean
checkout, and fixed what verification found (key length warnings, a coverage gap, formatting). The user
applies each step, runs the tests and commits with the AI trailer.
