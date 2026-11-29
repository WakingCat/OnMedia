import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app, get_db
from app.models.models import Base, User
from app.core.security import hash_password
from app.core.config import settings

SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture
def admin_user(db: sessionmaker = TestingSessionLocal()):
    admin = User(
        email="admin@test.com",
        password_hash=hash_password("test123"),
        company_name="Test Company",
        role="admin"
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin

@pytest.fixture
def admin_token():
    response = client.post(
        "/api/auth/login",
        json={"email": "admin@test.com", "password": "test123"}
    )
    return response.json()["access_token"]

class TestAuth:
    def test_login_success(self, admin_user):
        response = client.post(
            "/api/auth/login",
            json={"email": "admin@test.com", "password": "test123"}
        )
        assert response.status_code == 200
        assert "access_token" in response.json()
        assert response.json()["role"] == "admin"

    def test_login_invalid_credentials(self):
        response = client.post(
            "/api/auth/login",
            json={"email": "admin@test.com", "password": "wrong"}
        )
        assert response.status_code == 401

class TestAdmin:
    def test_list_users_requires_admin(self, admin_token):
        response = client.get(
            "/api/admin/users",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200

    def test_create_client_requires_admin(self, admin_token):
        response = client.post(
            "/api/admin/users",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "email": "client@test.com",
                "password": "test123",
                "company_name": "Client Corp"
            }
        )
        assert response.status_code == 200

class TestClipping:
    def test_feed_requires_auth(self):
        response = client.get("/api/clipping/feed")
        assert response.status_code == 403

    def test_feed_with_token(self, admin_token):
        response = client.get(
            "/api/clipping/feed",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200
        assert "alerts" in response.json()
