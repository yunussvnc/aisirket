import os
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

@pytest.fixture
def database(monkeypatch):
    base_url = make_url(os.environ["TEST_DATABASE_URL"])
    name = f"company_test_{uuid4().hex}"
    engine = create_engine(base_url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    url = base_url.set(database=name)
    with engine.connect() as connection:
        connection.exec_driver_sql(f'CREATE DATABASE "{name}"')
    monkeypatch.setenv("DATABASE_URL", url.render_as_string(hide_password=False))
    config = Config("alembic.ini")
    try:
        command.upgrade(config, "head")
        command.downgrade(config, "base")
        command.upgrade(config, "head")
        yield os.environ["DATABASE_URL"]
    finally:
        with engine.connect() as connection:
            connection.exec_driver_sql(f'DROP DATABASE "{name}" WITH (FORCE)')
        engine.dispose()
