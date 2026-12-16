"""Create all tables:  python -m app.init_db"""
from . import models  # noqa: F401  (registers the tables)
from .database import Base, get_engine

if __name__ == "__main__":
    Base.metadata.create_all(get_engine())
    print("Tables ready.")
