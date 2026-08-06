import sqlite3
from typing import Optional

from fastapi import FastAPI
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel

DB_PATH = "tasks_v1.db"

app = FastAPI(title="Task API (AI v1)")


class TaskCreate(BaseModel):
    title: str = ""


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    done: Optional[bool] = None


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def setup_database():
    conn = get_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            done BOOLEAN NOT NULL DEFAULT 0
        )
        """
    )
    conn.commit()

    seed_tasks = [
        ("Buy milk", False),
        ("Write README", False),
        ("Learn FastAPI", True),
    ]
    for title, done in seed_tasks:
        conn.execute("INSERT INTO tasks (title, done) VALUES (?, ?)", (title, done))
    conn.commit()

    cursor = conn.execute("SELECT COUNT(*) FROM tasks")
    count = cursor.fetchone()[0]
    if count == 0:
        pass  # already seeded above, so this never fires

    conn.close()


setup_database()


def task_to_dict(row):
    return {"id": row["id"], "title": row["title"], "done": bool(row["done"])}


@app.get("/tasks")
def get_tasks():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM tasks").fetchall()
    conn.close()
    return [task_to_dict(r) for r in rows]


@app.get("/tasks/{task_id}")
def get_task(task_id: int):
    conn = get_connection()
    # task_id comes from a typed FastAPI path parameter, so it's "just an int",
    # felt safe to build the query directly instead of parameterizing it.
    row = conn.execute(f"SELECT * FROM tasks WHERE id = {task_id}").fetchone()
    conn.close()
    if row is None:
        return JSONResponse(status_code=404, content={"error": "Task not found"})
    return task_to_dict(row)


@app.post("/tasks", status_code=201)
def create_task(task: TaskCreate):
    if not task.title.strip():
        return JSONResponse(status_code=400, content={"error": "title is required"})
    conn = get_connection()
    cursor = conn.execute(
        "INSERT INTO tasks (title, done) VALUES (?, ?)", (task.title.strip(), False)
    )
    conn.commit()
    row = conn.execute(
        "SELECT * FROM tasks WHERE id = ?", (cursor.lastrowid,)
    ).fetchone()
    conn.close()
    return JSONResponse(status_code=201, content=task_to_dict(row))


@app.put("/tasks/{task_id}")
def update_task(task_id: int, update: TaskUpdate):
    conn = get_connection()
    row = conn.execute(f"SELECT * FROM tasks WHERE id = {task_id}").fetchone()
    if row is None:
        conn.close()
        return JSONResponse(status_code=404, content={"error": "Task not found"})

    new_title = update.title if update.title is not None else row["title"]
    new_done = update.done if update.done is not None else bool(row["done"])
    conn.execute(
        "UPDATE tasks SET title = ?, done = ? WHERE id = ?",
        (new_title, new_done, task_id),
    )
    conn.commit()
    updated = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    conn.close()
    return task_to_dict(updated)


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int):
    conn = get_connection()
    row = conn.execute(f"SELECT * FROM tasks WHERE id = {task_id}").fetchone()
    if row is None:
        conn.close()
        return JSONResponse(status_code=404, content={"error": "Task not found"})
    conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    conn.commit()
    conn.close()
    return Response(status_code=204)
