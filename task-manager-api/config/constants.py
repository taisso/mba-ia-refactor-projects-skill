"""Constantes de domínio: valores das regras originais, agora com nome."""

TASK_STATUSES = ("pending", "in_progress", "done", "cancelled")
CLOSED_STATUSES = ("done", "cancelled")
DEFAULT_STATUS = "pending"

PRIORITY_MIN = 1
PRIORITY_MAX = 5
DEFAULT_PRIORITY = 3
HIGH_PRIORITY_MAX = 2
PRIORITY_LABELS = {1: "critical", 2: "high", 3: "medium", 4: "low", 5: "minimal"}

TITLE_MIN_LENGTH = 3
TITLE_MAX_LENGTH = 200

ROLES = ("user", "admin", "manager")
ROLE_USER = "user"
ROLE_ADMIN = "admin"
MIN_PASSWORD_LENGTH = 4
EMAIL_REGEX = r"^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$"

DEFAULT_COLOR = "#000000"
COLOR_REGEX = r"^#[0-9a-fA-F]{6}$"

DATE_FORMAT = "%Y-%m-%d"
RECENT_ACTIVITY_DAYS = 7
