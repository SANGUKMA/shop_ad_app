from huey import SqliteHuey
from src.core.config import PROJECT_ROOT

huey = SqliteHuey(
    name="beauty_shop",
    filename=str(PROJECT_ROOT / "huey.db"),
)
