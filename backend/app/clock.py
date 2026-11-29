"""The current time as a FastAPI dependency, so tests can freeze it (research R4)."""
from datetime import datetime, timezone


def get_now() -> datetime:
    """Current time as naive UTC (the format the database uses)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
