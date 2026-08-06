# Stage 4: SQL by hand

Query run directly against `tasks.db` (outside the API, via a raw `sqlite3`
connection, standing in for DB Browser's "Execute SQL" tab):

```sql
UPDATE tasks SET done = 1;
```

Result: 3 rows updated. Calling `GET /tasks` through the running API
immediately afterward, with no server restart, showed all three tasks with
`"done": true`. The API and the database file are the same source of truth;
there is no syncing step between them.
