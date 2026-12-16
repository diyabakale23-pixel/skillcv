from datetime import datetime, timezone


def ms(dt: datetime) -> int:
    """Naive-UTC datetime -> epoch milliseconds."""
    return int(dt.replace(tzinfo=timezone.utc).timestamp() * 1000)
