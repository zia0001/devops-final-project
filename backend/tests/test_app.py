import os
from unittest.mock import patch

os.environ["INIT_DB"] = "0"
from app import app


def test_create_task_rejects_empty_title_without_database_access():
    with patch("app.get_connection") as get_connection:
        response = app.test_client().post("/api/tasks", json={"title": "  "})
    assert response.status_code == 400
    get_connection.assert_not_called()


def test_metrics_endpoint_returns_prometheus_content():
    response = app.test_client().get("/metrics")
    assert response.status_code == 200
    assert b"task_tracker_http_requests_total" in response.data
