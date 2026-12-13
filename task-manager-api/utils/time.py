from datetime import datetime, timezone


def utcnow() -> datetime:
    """UTC atual sem tzinfo: mesmo formato que as colunas DateTime já armazenam no SQLite."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
