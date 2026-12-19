from database import db
from config.constants import DEFAULT_COLOR
from utils.time import utc_now


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300), nullable=True)
    color = db.Column(db.String(7), default=DEFAULT_COLOR)
    created_at = db.Column(db.DateTime, default=utc_now)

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
    def list_all():
        return db.session.execute(db.select(Category).order_by(Category.id)).scalars().all()

    @staticmethod
    def count():
        return db.session.execute(db.select(db.func.count(Category.id))).scalar_one()
