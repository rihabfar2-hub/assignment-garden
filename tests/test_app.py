"""Web-route tests for Assignment Garden."""
import app as web


def client(monkeypatch):
    web.app.config.update(TESTING=True)
    return web.app.test_client()


def test_homepage_renders_dashboard(monkeypatch):
    monkeypatch.setattr(web.db, "list_assignments", lambda: [])
    monkeypatch.setattr(web.db, "weekly_completed_count", lambda: 0)
    response = client(monkeypatch).get("/")
    assert response.status_code == 200
    assert b"Assignment Garden" in response.data
    assert b"Weekly progress" in response.data


def test_create_assignment_rejects_invalid_weight(monkeypatch):
    called = []
    monkeypatch.setattr(web.db, "add_assignment", lambda *args: called.append(args))
    response = client(monkeypatch).post("/assignments", data={
        "title": "My project", "module": "Computing",
        "weight": "not-a-number", "due": "2026-12-01",
        "steps": "Plan\\nBuild",
    })
    assert response.status_code == 302
    assert called == []


def test_create_assignment_saves_valid_data(monkeypatch):
    saved = []
    monkeypatch.setattr(web.db, "add_assignment", lambda *args: saved.append(args))
    response = client(monkeypatch).post("/assignments", data={
        "title": "My project", "module": "Computing",
        "weight": "25", "due": "2026-12-01",
        "steps": "Plan\\nBuild",
    })
    assert response.status_code == 302
    assert saved == [("My project", "Computing", 25, "2026-12-01", ["Plan", "Build"])]


def test_search_and_filter_query_is_bounded(monkeypatch):
    monkeypatch.setattr(web.db, "list_assignments", lambda: [])
    monkeypatch.setattr(web.db, "weekly_completed_count", lambda: 0)
    response = client(monkeypatch).get("/?q=" + ("a" * 200) + "&status=unknown")
    assert response.status_code == 200
