import pytest

from restaurant.app import create_app
from restaurant.container import build_container
from restaurant.database import Database
from restaurant.models import MenuItem
from restaurant.seed import seed_if_empty


@pytest.fixture
def db(tmp_path):
    database = Database(f"sqlite:///{tmp_path / 'test.db'}")
    database.create_all()
    yield database
    database.dispose()


@pytest.fixture
def session(db):
    session = db.session()
    seed_if_empty(session)
    yield session
    session.close()


@pytest.fixture
def services(session):
    return build_container(session)


@pytest.fixture
def dish(session):
    """Look up a seeded dish by name: dish("Beef Burger")."""

    def _find(name: str) -> MenuItem:
        return session.query(MenuItem).filter_by(name=name).one()

    return _find


@pytest.fixture
def client(tmp_path):
    app = create_app(f"sqlite:///{tmp_path / 'web.db'}")
    app.config["TESTING"] = True
    yield app.test_client()
    app.extensions["database"].dispose()