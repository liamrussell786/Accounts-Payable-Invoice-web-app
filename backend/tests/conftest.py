"""Every test gets a DB session bound to a transaction that is rolled back
at teardown, regardless of what the test does or whether it fails midway.
No test in this suite can leave residue in the dev database — it must stay
genuinely empty of transactional data outside of what tests create and
roll back within themselves."""

import pytest
from sqlalchemy.orm import Session

from app.database import engine


@pytest.fixture()
def db_session():
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection)
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()
