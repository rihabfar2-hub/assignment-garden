"""Pure business rules for Assignment Garden.

This module has no Flask or SQLite dependency: orthogonality keeps rules testable.
"""
from datetime import date

STEP_POINTS = 10
LEVEL_SIZE = 100
RANKS = ["Seedling", "Sprout", "Gardener", "Grower", "Botanist",
         "Head Gardener", "Master Gardener"]


def done_count(assignment):
    """Return the number of completed tasks."""
    return sum(1 for task in assignment["tasks"] if task["done"])


def is_bloomed(assignment):
    """A plant blooms only when it has at least one task and all are done."""
    tasks = assignment["tasks"]
    return bool(tasks) and done_count(assignment) == len(tasks)


def work_left(assignment):
    """Return remaining work as a percentage from 0 to 100."""
    total = len(assignment["tasks"])
    return 100 if total == 0 else round(100 * (total - done_count(assignment)) / total)


def total_points(assignments):
    """Derive XP from saved task state so scores cannot drift out of sync."""
    points = 0
    for assignment in assignments:
        points += done_count(assignment) * STEP_POINTS
        if is_bloomed(assignment):
            points += assignment["weight"] * 2
    return points


def level(points):
    return points // LEVEL_SIZE + 1


def rank_name(current_level):
    return RANKS[min(current_level - 1, len(RANKS) - 1)]


def days_left(due, today=None):
    return (date.fromisoformat(due) - (today or date.today())).days


def is_overdue(assignment, today=None):
    return not is_bloomed(assignment) and days_left(assignment["due"], today) < 0


def sort_key(assignment):
    return (is_bloomed(assignment),assignment["due"])


def plant_stage(assignment):
    """Translate task completion into a simple plant-growth stage."""
    if is_bloomed(assignment):
        return "In bloom"
    grown = 100 - work_left(assignment)
    return "Seed" if grown == 0 else "Sprout" if grown < 50 else "Budding"


def weekly_summary(assignments):
    """Return aggregate progress values for the dashboard."""
    total = sum(len(item["tasks"]) for item in assignments)
    completed = sum(done_count(item) for item in assignments)
    return {
        "total_tasks": total,
        "completed_tasks": completed,
        "completion_percent": round(100 * completed / total) if total else 0,
        "active_assignments": sum(not is_bloomed(item) for item in assignments),
        "bloomed_assignments": sum(is_bloomed(item) for item in assignments),
    }


def achievements(assignments, points):
    """Return earned badges based on transparent, explainable milestones."""
    completed = sum(done_count(item) for item in assignments)
    bloomed = sum(is_bloomed(item) for item in assignments)
    milestones = [
        ("first_seed", "First Seed", "Create your first assignment", bool(assignments)),
        ("first_bloom", "First Bloom", "Complete an assignment", bloomed >= 1),
        ("ten_tasks", "Green Fingers", "Complete 10 tasks", completed >= 10),
        ("level_five", "Master Grower", "Reach level 5", level(points) >= 5),
        ("three_blooms", "Flower Festival", "Complete 3 assignments", bloomed >= 3),
    ]
    return [{"id": key, "name": name, "description": description, "earned": earned}
            for key, name, description, earned in milestones]
