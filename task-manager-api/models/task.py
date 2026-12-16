from sqlalchemy import case, func
from sqlalchemy.orm import selectinload

from config.constants import CLOSED_STATUSES, DEFAULT_PRIORITY, DEFAULT_STATUS
from database import db
from utils.time import utcnow


class Task(db.Model):
    __tablename__ = "tasks"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=DEFAULT_STATUS)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship("User", backref="tasks")
    category = db.relationship("Category", backref="tasks")

    # ---- regras da entidade -------------------------------------------------
    def is_overdue(self, now=None):
        """Única definição de "atrasada": prazo vencido e task ainda aberta."""
        if not self.due_date:
            return False
        return self.due_date < (now or utcnow()) and self.status not in CLOSED_STATUSES

    # ---- serialização --------------------------------------------------------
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
        """Formato resumido de GET /users/<id>/tasks."""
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

    # ---- consultas -----------------------------------------------------------
    @staticmethod
    def get(task_id):
        return db.session.get(Task, task_id)

    @staticmethod
    def all_with_relations():
        stmt = db.select(Task).options(selectinload(Task.user), selectinload(Task.category)).order_by(Task.id)
        return db.session.execute(stmt).scalars().all()

    @staticmethod
    def for_user(user_id):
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
    def count(*conditions):
        return db.session.scalar(db.select(func.count(Task.id)).where(*conditions))

    @staticmethod
    def count_by(column):
        """{valor: quantidade} com um único GROUP BY."""
        return dict(db.session.execute(db.select(column, func.count(Task.id)).group_by(column)).all())

    @staticmethod
    def overdue(now):
        stmt = (
            db.select(Task)
            .where(Task.due_date.is_not(None), Task.due_date < now, Task.status.not_in(CLOSED_STATUSES))
            .order_by(Task.id)
        )
        return db.session.execute(stmt).scalars().all()

    @staticmethod
    def productivity_by_user():
        """[(User, total, concluídas)] para todos os usuários, numa query."""
        from models.user import User
        done = func.coalesce(func.sum(case((Task.status == "done", 1), else_=0)), 0)
        stmt = (
            db.select(User, func.count(Task.id), done)
            .outerjoin(Task, Task.user_id == User.id)
            .group_by(User.id)
            .order_by(User.id)
        )
        return db.session.execute(stmt).all()

    @staticmethod
    def delete_for_user(user_id):
        db.session.execute(db.delete(Task).where(Task.user_id == user_id))

    @staticmethod
    def detach_category(category_id):
        db.session.execute(db.update(Task).where(Task.category_id == category_id).values(category_id=None))
