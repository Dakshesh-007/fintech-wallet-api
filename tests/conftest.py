"""
Pytest configuration and fixtures for FinTech API tests
"""
import pytest
import os
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database import Base, get_db
from main import app

# Use separate test database
TEST_DATABASE_URL = "sqlite:///./test_fintech_wallet.db"

# Create test engine
test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False}
)

# Create test session
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="function")
def db_session():
    """
    Create a fresh database for each test function.
    """
    # Create tables
    Base.metadata.create_all(bind=test_engine)
    
    # Create session
    session = TestingSessionLocal()
    
    yield session
    
    # Cleanup
    session.close()
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture(scope="function")
def client(db_session):
    """
    Create a test client with overridden database dependency.
    """
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    
    # Disable rate limiting for tests
    from main import limiter
    limiter.enabled = False
    
    with TestClient(app) as test_client:
        yield test_client
    
    # Re-enable rate limiting
    limiter.enabled = True
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def alice_token(client):
    """
    Register Alice and return her authentication token.
    """
    # Register Alice
    client.post("/register", json={
        "username": "alice",
        "email": "alice@example.com",
        "password": "alicepass123"
    })
    
    # Login Alice
    response = client.post("/login", data={
        "username": "alice",
        "password": "alicepass123"
    })
    
    return response.json()["access_token"]


@pytest.fixture(scope="function")
def bob_token(client):
    """
    Register Bob and return his authentication token.
    """
    # Register Bob
    client.post("/register", json={
        "username": "bob",
        "email": "bob@example.com",
        "password": "bobpass123"
    })
    
    # Login Bob
    response = client.post("/login", data={
        "username": "bob",
        "password": "bobpass123"
    })
    
    return response.json()["access_token"]


def cleanup_test_db():
    """
    Remove test database file if it exists.
    """
    try:
        if os.path.exists("test_fintech_wallet.db"):
            os.remove("test_fintech_wallet.db")
    except PermissionError:
        # File is locked by another process, skip cleanup
        pass


# Cleanup before all tests
def pytest_sessionstart(session):
    """Called before test session starts."""
    cleanup_test_db()


def pytest_sessionfinish(session, exitstatus):
    """Called after test session ends."""
    # Don't cleanup here as connections might still be open
    pass
