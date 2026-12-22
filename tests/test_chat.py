
def test_create_chat_session(test_client):
    client, db, user = test_client

    response = client.post("/chat/session")

    assert response.status_code == 200

    data = response.json()

    assert data["message"] == "Чат-сессия успешно создана"
    assert "session_id" in data

def test_get_chat_history(test_client):
    client, db, user = test_client

    # Создаём сессию
    session_response = client.post("/chat/session")
    session_id = session_response.json()["session_id"]

    # Получаем историю
    response = client.get(f"/chat/history/{session_id}")

    assert response.status_code == 200
    assert response.json()["session_id"] == session_id
    assert response.json()["messages"] == []


def test_cannot_access_another_users_session(test_client):
    from main import app
    from deps import get_current_user
    from models import User

    client, db, user = test_client

    # Создаём сессию первого пользователя
    session_response = client.post("/chat/session")
    session_id = session_response.json()["session_id"]

    # Создаём второго пользователя
    another_user = User(
        username="anotheruser",
        email="another@example.com",
        hashed_password="test_password",
        is_active=True
    )

    db.add(another_user)
    db.commit()
    db.refresh(another_user)

    # Переключаем авторизацию на второго пользователя
    app.dependency_overrides[get_current_user] = lambda: another_user

    # Второй пользователь пытается открыть чужую историю
    response = client.get(f"/chat/history/{session_id}")

    assert response.status_code == 404
