"""Flask application entry point for Assignment Garden."""
import os
import sqlite3
from datetime import date, timedelta

from flask import Flask, flash, redirect, render_template, request, url_for

import database as db
import game_logic as game

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY", "development-only-change-me"),
)


def seed_if_empty():
    """Add optional demonstration data on first local launch."""
    if db.list_assignments():
        return
    today = date.today()

    def due(days):
        return (today + timedelta(days=days)).isoformat()

    first_id = db.add_assignment(
        "Python project report", "Computing", 50, due(8),
        ["Choose the app idea", "Design SQLite tables", "Build the interface",
         "Write PyTest tests", "Write the report"],
    )
    first_assignment = next(
        item for item in db.list_assignments() if item["id"] == first_id
    )
    for task in first_assignment["tasks"][:2]:
        db.toggle_task(task["id"])
    db.add_assignment(
        "Lab worksheet", "Mathematics", 10, due(-2),
        ["Questions 1–5", "Questions 6–10"],
    )
    db.add_assignment(
        "Business pitch slides", "Business", 30, due(12),
        ["Research the market", "Draft slides", "Rehearse"],
    )


def dashboard_data(search="", status="all"):
    """Prepare filtered dashboard data without putting business rules in templates."""
    assignments = db.list_assignments()
    for item in assignments:
        item.update(
            hp=game.work_left(item),
            stage=game.plant_stage(item),
            defeated=game.is_bloomed(item),
            days=game.days_left(item["due"]),
            overdue=game.is_overdue(item),
            completed=game.done_count(item),
            task_total=len(item["tasks"]),
        )
    if search:
        needle = search.casefold()
        assignments = [
            item for item in assignments
            if needle in item["title"].casefold()
            or needle in item["module"].casefold()
        ]
    if status == "active":
        assignments = [item for item in assignments if not item["defeated"]]
    elif status == "bloomed":
        assignments = [item for item in assignments if item["defeated"]]
    elif status == "overdue":
        assignments = [item for item in assignments if item["overdue"]]
    assignments.sort(key=game.sort_key )
    return assignments


@app.route("/")
def index():
    """Render dashboard and its search/filter controls."""
    search = request.args.get("q", "").strip()[:80]
    status = request.args.get("status", "all")
    if status not in {"all", "active", "bloomed", "overdue"}:
        status = "all"
    items = dashboard_data(search, status)
    all_items = db.list_assignments()
    points = game.total_points(all_items)
    current_level = game.level(points)
    summary = game.weekly_summary(all_items)
    return render_template(
        "index.html",
        items=items,
        pts=points,
        lv=current_level,
        rank=game.rank_name(current_level),
        into=points % game.LEVEL_SIZE,
        size=game.LEVEL_SIZE,
        defeated=sum(game.is_bloomed(item) for item in all_items),
        overdue=sum(game.is_overdue(item) for item in all_items),
        summary=summary,
        weekly_done=db.weekly_completed_count(),
        badges=game.achievements(all_items, points),
        search=search,
        status=status,
        today=date.today().isoformat(),
    )


@app.post("/assignments")
def create_assignment():
    """Validate and save a new assignment."""
    form = request.form
    title = form.get("title", "").strip()
    module = form.get("module", "").strip()
    due = form.get("due", "").strip()
    steps = [line.strip() for line in form.get("steps", "").splitlines()
             if line.strip()]
    try:
        weight = int(form.get("weight", "20"))
        if not title or len(title) > 100:
            raise ValueError("Enter a title of 1–100 characters.")
        if len(module) > 60:
            raise ValueError("Module must be 60 characters or fewer.")
        if not 1 <= weight <= 100:
            raise ValueError("Weight must be between 1 and 100.")
        date.fromisoformat(due)
        if len(steps) > 30 or any(len(step) > 160 for step in steps):
            raise ValueError("Use up to 30 steps, each no longer than 160 characters.")
    except (ValueError, TypeError):
        flash("Please check the assignment details. Weight must be 1–100 and the date must be valid.", "error")
        return redirect(url_for("index"))
    db.add_assignment(title, module, weight, due, steps)
    flash("Your assignment has been planted!", "success")
    return redirect(url_for("index"))


@app.post("/assignments/<int:aid>/tasks")
def create_task(aid):
    text = request.form.get("text", "").strip()
    if text and len(text) <= 160:
        try:
            db.add_task(aid, text)
            flash("New task added.", "success")
        except sqlite3.IntegrityError:
            flash("That assignment could not be found.", "error")
    else:
        flash("Enter a task of 1–160 characters.", "error")
    return redirect(url_for("index"))


@app.post("/assignments/<int:aid>/delete")
def remove_assignment(aid):
    db.delete_assignment(aid)
    flash("Assignment removed from your garden.", "success")
    return redirect(url_for("index"))


@app.post("/tasks/<int:tid>/toggle")
def flip_task(tid):
    db.toggle_task(tid)
    return redirect(url_for("index"))


@app.post("/tasks/<int:tid>/delete")
def remove_task(tid):
    db.delete_task(tid)
    return redirect(url_for("index"))


if __name__ == "__main__":
    db.init_db()
    seed_if_empty()
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
