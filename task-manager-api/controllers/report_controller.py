"""Relatórios: as regras de cálculo ficam aqui; o model só agrega."""
from datetime import timedelta

from config.constants import HIGH_PRIORITY_MAX, PRIORITY_LABELS, RECENT_ACTIVITY_DAYS, TASK_STATUSES
from errors import NotFoundError
from models.category import Category
from models.task import Task
from models.user import User
from utils.time import utcnow


def completion_rate(done, total):
    return round((done / total) * 100, 2) if total > 0 else 0


def summary_report():
    now = utcnow()
    by_status = Task.count_by(Task.status)
    by_priority = Task.count_by(Task.priority)
    overdue = Task.overdue(now)
    since = now - timedelta(days=RECENT_ACTIVITY_DAYS)

    return {
        "generated_at": str(now),
        "overview": {
            "total_tasks": Task.count(),
            "total_users": User.count(),
            "total_categories": Category.count(),
        },
        "tasks_by_status": {status: by_status.get(status, 0) for status in TASK_STATUSES},
        "tasks_by_priority": {label: by_priority.get(p, 0) for p, label in PRIORITY_LABELS.items()},
        "overdue": {
            "count": len(overdue),
            "tasks": [
                {"id": t.id, "title": t.title, "due_date": str(t.due_date), "days_overdue": (now - t.due_date).days}
                for t in overdue
            ],
        },
        "recent_activity": {
            "tasks_created_last_7_days": Task.count(Task.created_at >= since),
            "tasks_completed_last_7_days": Task.count(Task.status == "done", Task.updated_at >= since),
        },
        "user_productivity": [
            {
                "user_id": user.id,
                "user_name": user.name,
                "total_tasks": total,
                "completed_tasks": done,
                "completion_rate": completion_rate(done, total),
            }
            for user, total, done in Task.productivity_by_user()
        ],
    }


def user_report(user_id):
    user = User.get(user_id)
    if not user:
        raise NotFoundError("Usuário não encontrado")
    tasks = Task.for_user(user_id)
    counts = {status: 0 for status in TASK_STATUSES}
    for task in tasks:
        if task.status in counts:
            counts[task.status] += 1
    done = counts["done"]
    return {
        "user": {"id": user.id, "name": user.name, "email": user.email},
        "statistics": {
            "total_tasks": len(tasks),
            "done": done,
            "pending": counts["pending"],
            "in_progress": counts["in_progress"],
            "cancelled": counts["cancelled"],
            "overdue": sum(1 for t in tasks if t.is_overdue()),
            "high_priority": sum(1 for t in tasks if t.priority <= HIGH_PRIORITY_MAX),
            "completion_rate": completion_rate(done, len(tasks)),
        },
    }
