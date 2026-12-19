from datetime import timedelta

from config.constants import (
    HIGH_PRIORITY_MAX, PRIORITY_LABELS, RECENT_ACTIVITY_DAYS,
    STATUS_CANCELLED, STATUS_DONE, STATUS_IN_PROGRESS, STATUS_PENDING,
)
from controllers.task_controller import completion_rate
from errors import NotFoundError
from models.category import Category
from models.task import Task
from models.user import User
from utils.time import utc_now


def summary_report():
    now = utc_now()
    by_status = Task.count_by_status()
    by_priority = Task.count_by_priority()
    overdue_tasks = Task.open_with_due_date_before(now)
    since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
    totals = Task.totals_by_user()

    productivity = []
    for user in User.list_all():
        total, completed = totals.get(user.id, (0, 0))
        productivity.append({
            "user_id": user.id,
            "user_name": user.name,
            "total_tasks": total,
            "completed_tasks": completed,
            "completion_rate": completion_rate(completed, total),
        })

    return {
        "generated_at": str(now),
        "overview": {
            "total_tasks": Task.count(),
            "total_users": User.count(),
            "total_categories": Category.count(),
        },
        "tasks_by_status": {
            STATUS_PENDING: by_status.get(STATUS_PENDING, 0),
            STATUS_IN_PROGRESS: by_status.get(STATUS_IN_PROGRESS, 0),
            STATUS_DONE: by_status.get(STATUS_DONE, 0),
            STATUS_CANCELLED: by_status.get(STATUS_CANCELLED, 0),
        },
        "tasks_by_priority": {label: by_priority.get(level, 0) for level, label in PRIORITY_LABELS.items()},
        "overdue": {
            "count": len(overdue_tasks),
            "tasks": [
                {
                    "id": task.id,
                    "title": task.title,
                    "due_date": str(task.due_date),
                    "days_overdue": (now - task.due_date).days,
                }
                for task in overdue_tasks
            ],
        },
        "recent_activity": {
            "tasks_created_last_7_days": Task.count_created_since(since),
            "tasks_completed_last_7_days": Task.count_done_since(since),
        },
        "user_productivity": productivity,
    }


def user_report(user_id):
    user = User.get(user_id)
    if not user:
        raise NotFoundError("Usuário não encontrado")

    tasks = Task.list_for_user(user_id)
    now = utc_now()
    counts = {STATUS_DONE: 0, STATUS_PENDING: 0, STATUS_IN_PROGRESS: 0, STATUS_CANCELLED: 0}
    for task in tasks:
        if task.status in counts:
            counts[task.status] += 1
    total = len(tasks)

    return {
        "user": {"id": user.id, "name": user.name, "email": user.email},
        "statistics": {
            "total_tasks": total,
            "done": counts[STATUS_DONE],
            "pending": counts[STATUS_PENDING],
            "in_progress": counts[STATUS_IN_PROGRESS],
            "cancelled": counts[STATUS_CANCELLED],
            "overdue": sum(1 for task in tasks if task.is_overdue(now)),
            "high_priority": sum(1 for task in tasks if task.priority <= HIGH_PRIORITY_MAX),
            "completion_rate": completion_rate(counts[STATUS_DONE], total),
        },
    }
