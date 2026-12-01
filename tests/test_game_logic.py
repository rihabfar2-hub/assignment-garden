"""Unit tests for game rules and SQLite persistence."""
from datetime import date

import pytest

import database as db
import game_logic as game


def plant(done, total, weight=50, due="2026-12-01"):
    tasks = [{"done": i < done} for i in range(total)]
    return {"tasks": tasks, "weight": weight, "due": due}


@pytest.mark.parametrize("done,total,hp", [(0, 5, 100), (2, 5, 60), (5, 5, 0), (0, 0, 100)])
def test_work_left(done, total, hp):
    assert game.work_left(plant(done, total)) == hp


def test_defeat_needs_steps():
    assert game.is_bloomed(plant(3, 3))
    assert not game.is_bloomed(plant(0, 0))


def test_points_include_plant_bonus():
    assert game.total_points([plant(2, 5)]) == 20
    assert game.total_points([plant(3, 3, weight=30)]) == 90


def test_levels_and_ranks():
    assert game.level(0) == 1 and game.level(99) == 1 and game.level(100) == 2
    assert game.rank_name(2) == "Sprout"
    assert game.rank_name(99) == "Master Gardener"


def test_plant_stage():
    assert [game.plant_stage(plant(done, 4)) for done in (0, 1, 3, 4)] == [
        "Seed", "Sprout", "Budding", "In bloom"
    ]


def test_overdue():
    today = date(2026, 11, 23)
    assert game.is_overdue(plant(0, 2, due="2026-11-21"), today)
    assert not game.is_overdue(plant(2, 2, due="2026-11-21"), today)


def test_weekly_summary_and_achievements():
    assignments = [plant(3, 3, weight=20), plant(1, 4)]
    summary = game.weekly_summary(assignments)
    assert summary["total_tasks"] == 7
    assert summary["completed_tasks"] == 4
    assert summary["bloomed_assignments"] == 1
    earned = {badge["id"]: badge["earned"]
              for badge in game.achievements(assignments, game.total_points(assignments))}
    assert earned["first_seed"] is True
    assert earned["first_bloom"] is True
    assert earned["ten_tasks"] is False


def test_database_roundtrip_and_cascade(tmp_path):
    path = tmp_path / "test.db"
    db.init_db(path)
    assignment_id = db.add_assignment(
        "Essay", "English", 20, "2026-12-01", ["Plan", "Write"], path
    )
    items = db.list_assignments(path)
    db.toggle_task(items[0]["tasks"][0]["id"], path)
    assert game.work_left(db.list_assignments(path)[0]) == 50
    db.delete_assignment(assignment_id, path)
    assert db.list_assignments(path) == []


def test_database_migrates_legacy_task_table(tmp_path):
    import sqlite3
    path = tmp_path / "legacy.db"
    conn = sqlite3.connect(path)
    conn.executescript("""
        CREATE TABLE assignments (
            id INTEGER PRIMARY KEY, title TEXT NOT NULL, module TEXT DEFAULT '',
            weight INTEGER NOT NULL, due TEXT NOT NULL
        );
        CREATE TABLE tasks (
            id INTEGER PRIMARY KEY, assignment_id INTEGER NOT NULL,
            text TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0
        );
    """)
    conn.close()
    db.init_db(path)
    with db.connect(path) as migrated:
        columns = {row["name"] for row in migrated.execute("PRAGMA table_info(tasks)")}
    assert "completed_at" in columns


def test_weekly_completion_timestamp(tmp_path):
    path = tmp_path / "weekly.db"
    db.init_db(path)
    db.add_assignment("Essay", "English", 20, "2026-12-01", ["Draft"], path)
    task_id = db.list_assignments(path)[0]["tasks"][0]["id"]
    assert db.weekly_completed_count(path) == 0
    db.toggle_task(task_id, path)
    assert db.weekly_completed_count(path) == 1
    db.toggle_task(task_id, path)
    assert db.weekly_completed_count(path) == 0
