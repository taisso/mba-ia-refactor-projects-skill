from sqlalchemy import case, func, or_
from sqlalchemy.orm import joinedload

from config.constants import CLOSED_STATUSES, DONE_STATUS, HIGH_PRIORITY_MAX
from database import db
from utils.time import utcnow


class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default='pending')
    priority = db.Column(db.Integer, default=3)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', backref='tasks')
    category = db.relationship('Category', backref='tasks')

    # ---- regras da entidade -------------------------------------------------

    def is_overdue(self, now=None):
        if not self.due_date or self.status in CLOSED_STATUSES:
            return False
        return self.due_date < (now or utcnow())

    def set_tags(self, tags):
        self.tags = ','.join(tags) if isinstance(tags, list) else tags

    # ---- serialização --------------------------------------------------------

    def to_dict(self, include_overdue=False, include_relations=False, now=None):
        data = {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'user_id': self.user_id,
            'category_id': self.category_id,
            'created_at': str(self.created_at),
            'updated_at': str(self.updated_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'tags': self.tags.split(',') if self.tags else [],
        }
        if include_overdue:
            data['overdue'] = self.is_overdue(now)
        if include_relations:
            data['user_name'] = self.user.name if self.user else None
            data['category_name'] = self.category.name if self.category else None
        return data

    def to_summary_dict(self, now=None):
        """Formato reduzido usado em GET /users/<id>/tasks."""
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'created_at': str(self.created_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'overdue': self.is_overdue(now),
        }

    # ---- consultas -----------------------------------------------------------

    @classmethod
    def get(cls, task_id):
        return db.session.get(cls, task_id)

    @classmethod
    def _scalars(cls, stmt):
        return db.session.execute(stmt.order_by(cls.id)).scalars().all()

    @classmethod
    def list_with_relations(cls):
        stmt = db.select(cls).options(joinedload(cls.user), joinedload(cls.category))
        return db.session.execute(stmt.order_by(cls.id)).unique().scalars().all()

    @classmethod
    def list_for_user(cls, user_id):
        return cls._scalars(db.select(cls).filter_by(user_id=user_id))

    @classmethod
    def search(cls, text=None, status=None, priority=None, user_id=None):
        stmt = db.select(cls)
        if text:
            pattern = f'%{text}%'  # vai como bind parameter, não concatenado no SQL
            stmt = stmt.where(or_(cls.title.like(pattern), cls.description.like(pattern)))
        if status:
            stmt = stmt.where(cls.status == status)
        if priority is not None:
            stmt = stmt.where(cls.priority == priority)
        if user_id is not None:
            stmt = stmt.where(cls.user_id == user_id)
        return cls._scalars(stmt)

    @classmethod
    def _overdue_condition(cls, now):
        return db.and_(cls.due_date.is_not(None), cls.due_date < now, cls.status.not_in(CLOSED_STATUSES))

    @classmethod
    def list_overdue(cls, now):
        return cls._scalars(db.select(cls).where(cls._overdue_condition(now)))

    @classmethod
    def count(cls, *conditions):
        return db.session.scalar(db.select(func.count(cls.id)).where(*conditions))

    @classmethod
    def count_overdue(cls, now, user_id=None):
        conditions = [cls._overdue_condition(now)]
        if user_id is not None:
            conditions.append(cls.user_id == user_id)
        return cls.count(*conditions)

    @classmethod
    def count_high_priority(cls, user_id):
        return cls.count(cls.user_id == user_id, cls.priority <= HIGH_PRIORITY_MAX)

    @classmethod
    def count_grouped_by(cls, column, *conditions):
        stmt = db.select(column, func.count(cls.id)).where(*conditions).group_by(column)
        return dict(db.session.execute(stmt).all())

    @classmethod
    def completion_by_user(cls):
        """{user_id: (total, concluídas)} em uma única query agregada."""
        done = func.sum(case((cls.status == DONE_STATUS, 1), else_=0))
        stmt = db.select(cls.user_id, func.count(cls.id), done).group_by(cls.user_id)
        return {user_id: (total, completed or 0) for user_id, total, completed in db.session.execute(stmt)}

    @classmethod
    def delete_for_user(cls, user_id):
        db.session.execute(db.delete(cls).where(cls.user_id == user_id))
