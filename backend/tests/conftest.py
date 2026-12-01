from typing import Dict
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import _revoked_lock, _revoked_tokens
from app.database.base import Base
from app.database.connection import get_db
from app.main import app as fastapi_app
import app.models  # noqa: F401


SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


@event.listens_for(engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(autouse=True)
def reset_database():
    """Create fresh database tables and clear revoked tokens for every test."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with _revoked_lock:
        _revoked_tokens.clear()
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db_session():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    fastapi_app.dependency_overrides[get_db] = override_get_db
    with TestClient(fastapi_app) as test_client:
        yield test_client
    fastapi_app.dependency_overrides.clear()


def register_and_login(
    client: TestClient,
    name: str,
    email: str,
    password: str = "StrongPass123",
) -> Dict:
    """Helper to register a user, log in, and return user data + auth headers."""
    reg_res = client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": password},
    )
    assert reg_res.status_code == 201, reg_res.text

    login_res = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    assert login_res.status_code == 200, login_res.text
    payload = login_res.json()["data"]
    return {
        "user": payload["user"],
        "token": payload["access_token"],
        "headers": {"Authorization": f"Bearer {payload['access_token']}"},
    }


@pytest.fixture()
def user_alice(client: TestClient) -> Dict:
    return register_and_login(client, "Alice Owner", "alice@example.com")


@pytest.fixture()
def user_bob(client: TestClient) -> Dict:
    return register_and_login(client, "Bob Member", "bob@example.com")


@pytest.fixture()
def user_charlie(client: TestClient) -> Dict:
    return register_and_login(client, "Charlie Outsider", "charlie@example.com")
