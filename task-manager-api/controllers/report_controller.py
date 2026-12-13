"""Relatórios agregados (consultas com GROUP BY, sem N+1)."""
from datetime import timedelta

from config.constants import DONE_STATUS, PRIORITY_LABELS, RECENT_ACTIVITY_DAYS, TASK_STATUSES
from controllers.task_controller import completion_rate
from errors import NotFoundError
from models.category import Category
from models.task import Task
from models.user import User
from utils.time import utcnow


def summary_report():
    now = utcnow()
    since = now - timedelta(days=RECENT_ACTIVITY_DAYS)

    by_status = Task.count_grouped_by(Task.status)
    by_priority = Task.count_grouped_by(Task.priority)
    overdue_tasks = Task.list_overdue(now)
    completion = Task.completion_by_user()

    user_stats = []
    for user in User.list_all():
        total, completed = completion.get(user.id, (0, 0))
        user_stats.append({
            'user_id': user.id,
            'user_name': user.name,
            'total_tasks': total,
            'completed_tasks': completed,
            'completion_rate': completion_rate(completed, total),
        })

    return {
        'generated_at': str(now),
        'overview': {
            'total_tasks': sum(by_status.values()),
            'total_users': User.count(),
            'total_categories': Category.count(),
        },
        'tasks_by_status': {status: by_status.get(status, 0) for status in TASK_STATUSES},
        'tasks_by_priority': {label: by_priority.get(p, 0) for p, label in PRIORITY_LABELS.items()},
        'overdue': {
            'count': len(overdue_tasks),
            'tasks': [
                {
                    'id': t.id,
                    'title': t.title,
                    'due_date': str(t.due_date),
                    'days_overdue': (now - t.due_date).days,
                }
                for t in overdue_tasks
            ],
        },
        'recent_activity': {
            'tasks_created_last_7_days': Task.count(Task.created_at >= since),
            'tasks_completed_last_7_days': Task.count(Task.status == DONE_STATUS, Task.updated_at >= since),
        },
        'user_productivity': user_stats,
    }


def user_report(user_id):
    user = User.get(user_id)
    if not user:
        raise NotFoundError('Usuário não encontrado')

    now = utcnow()
    by_status = Task.count_grouped_by(Task.status, Task.user_id == user_id)
    total = sum(by_status.values())
    done = by_status.get(DONE_STATUS, 0)
    statistics = {status: by_status.get(status, 0) for status in TASK_STATUSES}
    statistics.update({
        'total_tasks': total,
        'overdue': Task.count_overdue(now, user_id=user_id),
        'high_priority': Task.count_high_priority(user_id),
        'completion_rate': completion_rate(done, total),
    })
    return {
        'user': {'id': user.id, 'name': user.name, 'email': user.email},
        'statistics': statistics,
    }
