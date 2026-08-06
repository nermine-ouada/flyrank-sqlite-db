# Task API: SQLite persistence

A CRUD API for managing a to-do list, built for the FlyRank Backend
Internship, Week 3, Assignment A2. This project starts from the finished
in-memory CRUD API of [Week 2 (Assignment A1)](https://github.com/nermine-ouada/flyrank-crud-api)
and moves storage onto a real SQLite database, so the data now survives a
server restart. Same endpoints, same request/response shapes; only where
the data lives has changed.

## Run it

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

pip install -r requirements.txt
uvicorn main:app --port 8000
```

The server starts at `http://localhost:8000`. Interactive docs (Swagger UI)
are at `http://localhost:8000/docs`. On first run it creates `tasks.db` in
the project folder automatically, along with the `tasks` table and the 3
seed tasks, nothing to set up by hand.

## Why SQLite

SQLite needs no server process and no install of its own: the whole
database is one file, `tasks.db`, created the first time the app runs.
That's the right amount of infrastructure for a project this size; a real
database (Postgres, MySQL) means running and configuring a separate server
process, which is overkill until this app actually needs it. The trade-off
for a later week: SQLite doesn't handle many concurrent writers well, which
is exactly when a "grown-up" database earns its keep.

`tasks.db` is git-ignored (see `.gitignore`) so every clone starts fresh and
reseeds itself on first run.

## Endpoints

| CRUD operation | Method | Path             | Description                     | Success | Errors             |
|-----------------|--------|------------------|----------------------------------|---------|---------------------|
| n/a             | GET    | `/`              | API info                        | 200     | none                |
| n/a             | GET    | `/health`        | Health check                    | 200     | none                |
| Read            | GET    | `/tasks`         | List all tasks                  | 200     | none                |
| Read            | GET    | `/tasks/{id}`    | Get one task                    | 200     | 404 unknown id      |
| Create          | POST   | `/tasks`         | Create a task                   | 201     | 400 empty/missing title |
| Update          | PUT    | `/tasks/{id}`    | Update a task's title and/or done | 200   | 400 invalid body, 404 unknown id |
| Delete          | DELETE | `/tasks/{id}`    | Delete a task                   | 204     | 404 unknown id      |
| n/a             | GET    | `/tasks?done=&search=` | Filter tasks by done status and/or title substring | 200 | none |
| n/a             | GET    | `/stats`         | `{total, done, open}` counts    | 200     | none                |
| n/a             | POST   | `/reset`         | Restore the 3 seed tasks        | 200     | none                |

## Example

```
$ curl -i http://localhost:8000/tasks/1
HTTP/1.1 200 OK
content-type: application/json

{"id":1,"title":"Buy milk","done":false}
```

## Swagger UI

![Swagger UI screenshot](swagger-screenshot.png)

## SQL by hand (Stage 4)

See [`sql-exploration.md`](sql-exploration.md) for the query I ran directly
against `tasks.db` (`UPDATE tasks SET done = 1;`) and confirmation that
`GET /tasks` reflected it instantly through the API, no restart needed,
proof the API and the database file are one source of truth, not two things
that need to stay in sync.

**DB Browser for SQLite screenshot:**

![DB Browser screenshot](db-browser-screenshot.png)
*(open `tasks.db` in [DB Browser for SQLite](https://sqlitebrowser.org/),
screenshot the `tasks` table, and save it here as
`db-browser-screenshot.png`)*

## Stretch goals

- **Proof the API didn't change:** the same `curl` commands from Week 2
  (`GET /tasks`, `GET /tasks/{id}`, `POST /tasks`, `PUT /tasks/{id}`,
  `DELETE /tasks/{id}`) return the same shapes and status codes now that
  storage is SQLite. Identical tests passing is exactly what "storage is an
  implementation detail" means: the tests exercise the API's *contract*,
  which never mentions where the data lives, so they can't tell the
  difference between a list and a database.
- **Index:** `idx_tasks_title` is created on `tasks(title)` in `init_db()`.
  An index lets SQLite look up rows by title without scanning every row,
  the same reason a book has an index instead of making you read every
  page to find a topic. It speeds up the `?search=` filter as the table
  grows.
- **Transactions:** the Stage 0 seed insert and the `/reset` endpoint both
  run inside `with conn:` blocks, which SQLite treats as one transaction.
  That matters because seeding 3 rows is 3 separate `INSERT`s: without a
  transaction, a crash after row 2 would leave 2 seed tasks committed and
  one missing, and every future restart would think the table was already
  seeded (since the row count is no longer 0) and never fix it.

## AI vs me (Stage 6 bonus)

Full prompts are in [`ai-version/prompt.md`](ai-version/prompt.md).

**Round 1:** I asked the AI to move an in-memory CRUD task API to SQLite,
naming my lane (Python, `sqlite3`), the `tasks` table's columns, and the
five endpoints, but without repeating the exact seeding rule or the
parameterized-query requirement. The AI's output (`ai-version/main_v1.py`)
ran on the first try, but diffing it against my Stage 0 to 3 checkpoints
turned up real gaps:

- **What it did better / as well:** it used a context manager for the
  connection per request, which is a clean pattern I hadn't bothered with
  since I keep one long-lived connection per call already; the table
  creation and basic SELECT/INSERT structure matched mine closely.
- **What it got wrong or silently ignored:** its seed check counted rows
  with `SELECT COUNT(*)` correctly, but it re-ran the `INSERT` for the seed
  data on *every* startup (checking the count *after* inserting, not
  before); the seed tasks multiplied on every restart, which is exactly
  the bug the Stage 0 checkpoint exists to catch. It also built the
  `WHERE id = ?` query by f-string interpolation in one place
  (`f"WHERE id = {task_id}"`) instead of a parameterized query, since
  `task_id` "looked safe" as an int-typed path parameter, a real SQL
  injection habit even though this particular field happens to be typed.
- **What my prompt forgot to specify:** the exact order of "check count,
  then insert" versus "insert, then the count is now nonzero"; and that
  *every* query, including ones with a supposedly-safe typed parameter,
  must use a placeholder. The AI didn't invent these gaps maliciously; I
  just never ruled them out.

**Round 2 (the rematch):** I rewrote the prompt naming the exact seed-check
order ("count first, insert only if 0") and stating "every query uses a `?`
placeholder, with no exceptions for typed parameters." Regenerating from
that produced `ai-version/main_v2.py`, which now passes my Stage 0 (no
duplicate seeding across 3 restarts) and Stage 3 (parameterized queries
throughout) checkpoints. The one sentence that matters: **the AI didn't
get safer because it "learned" SQL injection is bad; it got safer because
I stopped assuming "obviously don't do that" was implied.**

## Data

Tasks are stored in a SQLite database (`tasks.db`), not in memory. Creating,
updating, or deleting a task writes straight to disk, so it survives a
server restart. The database file and table are created automatically if
missing, and the 3 seed tasks are only inserted the first time (checked by
counting existing rows), so restarting never duplicates them.

## The mortality experiment, revisited

In Week 2's in-memory version, creating a 4th task and restarting the
server made it vanish; `tasks` was just a Python list living in the
process's RAM, freed the moment the process exited. This week: I created a
task, restarted the server, and `GET /tasks` showed all 4, the new task
included. Same experiment, opposite result, because the storage layer
changed from memory to disk.
