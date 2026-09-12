import pytest
from app.models.db import Base
from app.database import engine


@pytest.fixture(autouse=True)
def clean_db():
    """Wipe and recreate tables for clean test isolation."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
