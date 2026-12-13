import hashlib
import re
from hmac import compare_digest

from werkzeug.security import check_password_hash, generate_password_hash

from config.constants import ADMIN_ROLE
from database import db
from utils.time import utcnow

# Hashes gravados pela versão anterior (MD5 hex, sem salt). Só são aceitos para
# verificação no login, que em seguida regrava a senha com scrypt (ver needs_rehash).
_LEGACY_MD5 = re.compile(r'^[0-9a-f]{32}$')


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default='user')
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    def set_password(self, raw_password):
        self.password = generate_password_hash(raw_password)

    def needs_rehash(self):
        return bool(_LEGACY_MD5.match(self.password or ''))

    def check_password(self, raw_password):
        if self.needs_rehash():
            legacy = hashlib.md5(raw_password.encode()).hexdigest()
            return compare_digest(self.password, legacy)
        return check_password_hash(self.password, raw_password)

    def is_admin(self):
        return self.role == ADMIN_ROLE

    @classmethod
    def get(cls, user_id):
        return db.session.get(cls, user_id)

    @classmethod
    def find_by_email(cls, email):
        return db.session.execute(db.select(cls).filter_by(email=email)).scalar_one_or_none()

    @classmethod
    def list_all(cls):
        return db.session.execute(db.select(cls).order_by(cls.id)).scalars().all()

    @classmethod
    def count(cls):
        return db.session.scalar(db.select(db.func.count(cls.id)))
