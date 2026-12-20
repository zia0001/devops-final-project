import os
import time

import psycopg
from flask import Flask, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, generate_latest

app = Flask(__name__)
REQUESTS = Counter("task_tracker_http_requests_total", "HTTP requests", ["method", "endpoint", "status"])


def get_connection():
    return psycopg.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        dbname=os.environ.get("POSTGRES_DB", "tasks"),
        user=os.environ.get("POSTGRES_USER", "tasks"),
        password=os.environ.get("POSTGRES_PASSWORD", ""),
        connect_timeout=3,
    )


def initialize_database():
    for attempt in range(10):
        try:
            with get_connection() as connection:
                connection.execute(
                    "CREATE TABLE IF NOT EXISTS tasks ("
                    "id SERIAL PRIMARY KEY, "
                    "title TEXT NOT NULL, "
                    "done BOOLEAN NOT NULL DEFAULT FALSE, "
                    "created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())"
                )
            return
        except psycopg.OperationalError:
            if attempt == 9:
                raise
            time.sleep(2)


@app.after_request
def count_request(response):
    REQUESTS.labels(request.method, request.endpoint or "unknown", str(response.status_code)).inc()
    return response


@app.get("/api/health")
def health():
    try:
        with get_connection() as connection:
            connection.execute("SELECT 1")
    except psycopg.Error:
        return jsonify(status="unhealthy"), 503
    return jsonify(status="ok")


@app.get("/api/tasks")
def list_tasks():
    with get_connection() as connection:
        rows = connection.execute("SELECT id, title, done FROM tasks ORDER BY id DESC").fetchall()
    return jsonify([{"id": row[0], "title": row[1], "done": row[2]} for row in rows])


@app.post("/api/tasks")
def create_task():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Send a JSON object"), 400
    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        return jsonify(error="Task title cannot be empty"), 400
    if len(title.strip()) > 120:
        return jsonify(error="Task title must be 120 characters or fewer"), 400
    with get_connection() as connection:
        row = connection.execute(
            "INSERT INTO tasks (title) VALUES (%s) RETURNING id, title, done",
            (title.strip(),),
        ).fetchone()
    return jsonify({"id": row[0], "title": row[1], "done": row[2]}), 201


@app.patch("/api/tasks/<int:task_id>")
def update_task(task_id):
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("done"), bool):
        return jsonify(error="done must be true or false"), 400
    with get_connection() as connection:
        row = connection.execute(
            "UPDATE tasks SET done = %s WHERE id = %s RETURNING id, title, done",
            (data["done"], task_id),
        ).fetchone()
    if row is None:
        return jsonify(error="Task not found"), 404
    return jsonify({"id": row[0], "title": row[1], "done": row[2]})


@app.delete("/api/tasks/<int:task_id>")
def delete_task(task_id):
    with get_connection() as connection:
        cursor = connection.execute("DELETE FROM tasks WHERE id = %s", (task_id,))
    if cursor.rowcount == 0:
        return jsonify(error="Task not found"), 404
    return "", 204


@app.get("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


if os.environ.get("INIT_DB", "1") == "1":
    initialize_database()
