from datetime import datetime, timezone


def utc_now():
    """UTC atual sem tzinfo (o banco guarda datetimes naive em UTC)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
