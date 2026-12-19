from sqlalchemy import case, func
from sqlalchemy.orm import joinedload

from database import db
from config.constants import CLOSED_STATUSES, DEFAULT_PRIORITY, DEFAULT_STATUS, STATUS_DONE
from utils.time import utc_now


class Task(db.Model):
    __tablename__ = "tasks"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=DEFAULT_STATUS)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship("User", backref="tasks")
    category = db.relationship("Category", backref="tasks")

    # ---- regras da entidade -------------------------------------------------
    def is_overdue(self, now=None):
        if not self.due_date or self.status in CLOSED_STATUSES:
            return False
        return self.due_date < (now or utc_now())

    # ---- serialização -------------------------------------------------------
    def to_dict(self, include_overdue=False, include_relations=False):
        data = {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "priority": self.priority,
            "user_id": self.user_id,
            "category_id": self.category_id,
            "created_at": str(self.created_at),
            "updated_at": str(self.updated_at),
            "due_date": str(self.due_date) if self.due_date else None,
            "tags": self.tags.split(",") if self.tags else [],
        }
        if include_overdue:
            data["overdue"] = self.is_overdue()
        if include_relations:
            data["user_name"] = self.user.name if self.user else None
            data["category_name"] = self.category.name if self.category else None
        return data

    def to_summary_dict(self):
        """Formato de GET /users/<id>/tasks."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "priority": self.priority,
            "created_at": str(self.created_at),
            "due_date": str(self.due_date) if self.due_date else None,
            "overdue": self.is_overdue(),
        }

    # ---- consultas ----------------------------------------------------------
    @staticmethod
    def get(task_id):
        return db.session.get(Task, task_id)

    @staticmethod
    def list_with_relations():
        stmt = db.select(Task).options(joinedload(Task.user), joinedload(Task.category)).order_by(Task.id)
        return db.session.execute(stmt).scalars().all()

    @staticmethod
    def list_all():
        return db.session.execute(db.select(Task).order_by(Task.id)).scalars().all()

    @staticmethod
    def list_for_user(user_id):
        return db.session.execute(db.select(Task).filter_by(user_id=user_id).order_by(Task.id)).scalars().all()

    @staticmethod
    def search(text=None, status=None, priority=None, user_id=None):
        stmt = db.select(Task)
        if text:
            pattern = f"%{text}%"
            stmt = stmt.where(db.or_(Task.title.like(pattern), Task.description.like(pattern)))
        if status:
            stmt = stmt.where(Task.status == status)
        if priority is not None:
            stmt = stmt.where(Task.priority == priority)
        if user_id is not None:
            stmt = stmt.where(Task.user_id == user_id)
        return db.session.execute(stmt.order_by(Task.id)).scalars().all()

    @staticmethod
    def count():
        return db.session.execute(db.select(func.count(Task.id))).scalar_one()

    @staticmethod
    def count_by_status():
        rows = db.session.execute(db.select(Task.status, func.count(Task.id)).group_by(Task.status)).all()
        return {status: total for status, total in rows}

    @staticmethod
    def count_by_priority():
        rows = db.session.execute(db.select(Task.priority, func.count(Task.id)).group_by(Task.priority)).all()
        return {priority: total for priority, total in rows}

    @staticmethod
    def count_by_category():
        rows = db.session.execute(
            db.select(Task.category_id, func.count(Task.id)).group_by(Task.category_id)
        ).all()
        return {category_id: total for category_id, total in rows}

    @staticmethod
    def totals_by_user():
        """{user_id: (total, concluídas)} em uma única query."""
        done = func.sum(case((Task.status == STATUS_DONE, 1), else_=0))
        rows = db.session.execute(
            db.select(Task.user_id, func.count(Task.id), done).group_by(Task.user_id)
        ).all()
        return {user_id: (total, completed or 0) for user_id, total, completed in rows}

    @staticmethod
    def open_with_due_date_before(moment):
        stmt = (
            db.select(Task)
            .where(Task.due_date.is_not(None), Task.due_date < moment, Task.status.not_in(CLOSED_STATUSES))
            .order_by(Task.id)
        )
        return db.session.execute(stmt).scalars().all()

    @staticmethod
    def count_created_since(moment):
        return db.session.execute(db.select(func.count(Task.id)).where(Task.created_at >= moment)).scalar_one()

    @staticmethod
    def count_done_since(moment):
        stmt = db.select(func.count(Task.id)).where(Task.status == STATUS_DONE, Task.updated_at >= moment)
        return db.session.execute(stmt).scalar_one()

    @staticmethod
    def delete_for_user(user_id):
        db.session.execute(db.delete(Task).where(Task.user_id == user_id))
