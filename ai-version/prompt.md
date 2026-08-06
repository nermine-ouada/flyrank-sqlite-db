# Stage 6 bonus: AI rematch prompts

## v1 (loose, round 1)

> I have a FastAPI to-do app that currently stores tasks in a Python list
> in memory (fields: id, title, done). Rewrite the storage to use SQLite
> instead, with Python's built-in `sqlite3` module. Keep the same five
> endpoints: GET /tasks, GET /tasks/{id}, POST /tasks, PUT /tasks/{id},
> DELETE /tasks/{id}. The table should be called `tasks` with columns id,
> title, done. Seed it with 3 example tasks if it's empty. Use a database
> file called tasks.db.

## v2 (precise, round 2 / the rematch)

> I have a FastAPI to-do app that currently stores tasks in a Python list
> in memory (fields: id, title, done). Rewrite the storage to use SQLite
> instead, with Python's built-in `sqlite3` module, in a file called
> tasks.db. Keep the same five endpoints: GET /tasks, GET /tasks/{id},
> POST /tasks, PUT /tasks/{id}, DELETE /tasks/{id}, with identical
> request/response shapes and status codes to before (200/201/204/400/404,
> each error as `{"error": "..."}`).
>
> Two rules, non-negotiable:
> 1. On startup, check `SELECT COUNT(*) FROM tasks` **before** inserting
>    anything. Only insert the 3 seed tasks if that count is exactly 0.
>    Never insert the seed data unconditionally or after counting rows
>    that include the seed insert itself; restarting the app must never
>    duplicate the seed tasks.
> 2. Every single SQL query, with no exceptions, must use a `?`
>    placeholder for any value that isn't a fixed literal in the code,
>    including path parameters that are already typed as `int` by
>    FastAPI. Never build a query with an f-string or `.format()`, even
>    for values you think are "safe."
