import sqlite3
from pathlib import Path
from typing import Optional

from fastapi import FastAPI
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel

DB_PATH = Path(__file__).parent / "tasks.db"

app = FastAPI(
    title="Task API",
    version="2.0",
    description="A CRUD API for managing a to-do list, backed by SQLite.",
)


class TaskCreate(BaseModel):
    title: str = ""


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    done: Optional[bool] = None

SEED_TASKS = [
    {"id": 1, "title": "Buy milk", "done": False},
    {"id": 2, "title": "Write README", "done": False},
    {"id": 3, "title": "Learn FastAPI", "done": True},
]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                done INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_title ON tasks(title)")
        count = conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
        if count == 0:
            with conn:
                conn.executemany(
                    "INSERT INTO tasks (title, done) VALUES (?, ?)",
                    [(t["title"], int(t["done"])) for t in SEED_TASKS],
                )
    finally:
        conn.close()


init_db()


def row_to_task(row):
    return {"id": row["id"], "title": row["title"], "done": bool(row["done"])}


@app.get("/", summary="API info")
def root():
    return {"name": "Task API", "version": "2.0", "endpoints": ["/tasks"]}


@app.get("/health", summary="Health check")
def health():
    return {"status": "ok"}


@app.get("/tasks", summary="List all tasks")
def list_tasks(done: Optional[bool] = None, search: Optional[str] = None):
    query = "SELECT * FROM tasks WHERE 1=1"
    params = []
    if done is not None:
        query += " AND done = ?"
        params.append(int(done))
    if search is not None:
        query += " AND title LIKE ?"
        params.append(f"%{search}%")

    conn = get_db()
    try:
        rows = conn.execute(query, params).fetchall()
        return [row_to_task(r) for r in rows]
    finally:
        conn.close()


@app.get("/stats", summary="Task counts")
def stats():
    conn = get_db()
    try:
        total = conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
        done_count = conn.execute(
            "SELECT COUNT(*) FROM tasks WHERE done = 1"
        ).fetchone()[0]
    finally:
        conn.close()
    return {"total": total, "done": done_count, "open": total - done_count}


@app.post("/reset", summary="Restore the 3 example tasks")
def reset_tasks():
    conn = get_db()
    try:
        with conn:
            conn.execute("DELETE FROM tasks")
            conn.executemany(
                "INSERT INTO tasks (id, title, done) VALUES (?, ?, ?)",
                [(t["id"], t["title"], int(t["done"])) for t in SEED_TASKS],
            )
        rows = conn.execute("SELECT * FROM tasks ORDER BY id").fetchall()
    finally:
        conn.close()
    return [row_to_task(r) for r in rows]


@app.get("/tasks/{task_id}", summary="Get a single task")
def get_task(task_id: int):
    conn = get_db()
    try:
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    finally:
        conn.close()
    if row is None:
        return JSONResponse(status_code=404, content={"error": f"Task {task_id} not found"})
    return row_to_task(row)


@app.post("/tasks", status_code=201, summary="Create a task")
def create_task(task: TaskCreate):
    title = task.title.strip()
    if not title:
        return JSONResponse(status_code=400, content={"error": "title is required"})

    conn = get_db()
    try:
        with conn:
            cursor = conn.execute(
                "INSERT INTO tasks (title, done) VALUES (?, ?)", (title, 0)
            )
        row = conn.execute(
            "SELECT * FROM tasks WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
    finally:
        conn.close()
    return JSONResponse(status_code=201, content=row_to_task(row))


@app.put("/tasks/{task_id}", summary="Update a task")
def update_task(task_id: int, update: TaskUpdate):
    if update.title is None and update.done is None:
        return JSONResponse(status_code=400, content={"error": "title and/or done is required"})
    if update.title is not None and not update.title.strip():
        return JSONResponse(status_code=400, content={"error": "title cannot be empty"})

    conn = get_db()
    try:
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if row is None:
            return JSONResponse(status_code=404, content={"error": f"Task {task_id} not found"})

        new_title = update.title.strip() if update.title is not None else row["title"]
        new_done = int(update.done) if update.done is not None else row["done"]

        with conn:
            conn.execute(
                "UPDATE tasks SET title = ?, done = ? WHERE id = ?",
                (new_title, new_done, task_id),
            )
        updated = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    finally:
        conn.close()
    return row_to_task(updated)


@app.delete("/tasks/{task_id}", status_code=204, summary="Delete a task")
def delete_task(task_id: int):
    conn = get_db()
    try:
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if row is None:
            return JSONResponse(status_code=404, content={"error": f"Task {task_id} not found"})
        with conn:
            conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    finally:
        conn.close()
    return Response(status_code=204)
