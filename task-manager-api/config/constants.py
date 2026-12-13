"""Constantes de domínio (valores idênticos às regras originais)."""

TASK_STATUSES = ("pending", "in_progress", "done", "cancelled")
DEFAULT_STATUS = "pending"
CLOSED_STATUSES = ("done", "cancelled")  # tasks nesses status nunca ficam "atrasadas"
DONE_STATUS = "done"

PRIORITY_MIN = 1
PRIORITY_MAX = 5
DEFAULT_PRIORITY = 3
HIGH_PRIORITY_MAX = 2  # prioridades 1 e 2 contam como "alta" no relatório por usuário
PRIORITY_LABELS = {1: "critical", 2: "high", 3: "medium", 4: "low", 5: "minimal"}

TITLE_MIN_LENGTH = 3
TITLE_MAX_LENGTH = 200

USER_ROLES = ("user", "admin", "manager")
DEFAULT_ROLE = "user"
ADMIN_ROLE = "admin"
MIN_PASSWORD_LENGTH = 4  # mantido por contrato; recomenda-se aumentar

EMAIL_PATTERN = r"^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$"
DATE_FORMAT = "%Y-%m-%d"
DEFAULT_COLOR = "#000000"
RECENT_ACTIVITY_DAYS = 7
