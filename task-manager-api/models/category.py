from sqlalchemy import func

from config.constants import DEFAULT_COLOR
from database import db
from utils.time import utcnow


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300), nullable=True)
    color = db.Column(db.String(7), default=DEFAULT_COLOR)
    created_at = db.Column(db.DateTime, default=utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "color": self.color,
            "created_at": str(self.created_at),
        }

    @staticmethod
    def get(category_id):
        return db.session.get(Category, category_id)

    @staticmethod
    def count():
        return db.session.scalar(db.select(func.count(Category.id)))

    @staticmethod
    def all_with_task_count():
        """[(Category, task_count)] numa única query (LEFT JOIN + GROUP BY)."""
        from models.task import Task
        stmt = (
            db.select(Category, func.count(Task.id))
            .outerjoin(Task, Task.category_id == Category.id)
            .group_by(Category.id)
            .order_by(Category.id)
        )
        return db.session.execute(stmt).all()
