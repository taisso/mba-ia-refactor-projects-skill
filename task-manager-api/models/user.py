from sqlalchemy import func

from config.constants import ROLE_ADMIN, ROLE_USER
from database import db
from services import password_service
from utils.time import utcnow


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=ROLE_USER)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    def to_dict(self):
        # Nunca serializa o hash da senha.
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "role": self.role,
            "active": self.active,
            "created_at": str(self.created_at),
        }

    def set_password(self, raw_password):
        self.password = password_service.hash_password(raw_password)

    def check_password(self, raw_password):
        return password_service.verify_password(self.password, raw_password)

    def needs_rehash(self):
        return password_service.is_legacy_hash(self.password)

    def is_admin(self):
        return self.role == ROLE_ADMIN

    @staticmethod
    def get(user_id):
        return db.session.get(User, user_id)

    @staticmethod
    def find_by_email(email):
        return db.session.execute(db.select(User).filter_by(email=email)).scalar_one_or_none()

    @staticmethod
    def all_with_task_count():
        """[(User, task_count)] numa única query."""
        from models.task import Task
        stmt = (
            db.select(User, func.count(Task.id))
            .outerjoin(Task, Task.user_id == User.id)
            .group_by(User.id)
            .order_by(User.id)
        )
        return db.session.execute(stmt).all()

    @staticmethod
    def count():
        return db.session.scalar(db.select(func.count(User.id)))
