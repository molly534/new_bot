
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from main import app
from database import Base, get_db
from deps import get_current_user
from models import User


@pytest.fixture
def test_client():
    # Создаём временную базу данных для тестов
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine
    )

    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()

    # Создаём тестового пользователя
    user = User(
        username="testuser",
        email="test@example.com",
        hashed_password="test_password",
        is_active=True
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    # Подменяем подключение к основной базе
    def override_get_db():
        yield db

    # Подменяем проверку авторизации
    def override_get_current_user():
        return user

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_get_current_user

    with TestClient(app) as client:
        yield client, db, user

    # Очищаем тестовую среду
    app.dependency_overrides.clear()
    db.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
