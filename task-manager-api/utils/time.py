from datetime import datetime, timezone


def utcnow():
    """Agora em UTC, naive, no mesmo formato que as colunas DateTime existentes guardam."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
