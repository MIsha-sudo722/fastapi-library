from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_home_page_status():
    """Тест 1: Главная страница открывается и отдаёт 200 OK."""
    response = client.get("/")
    assert response.status_code == 200


def test_home_page_html():
    """Тест 2: Главная страница возвращает HTML-документ."""
    response = client.get("/")
    assert "text/html" in response.headers["content-type"]


def test_home_page_title():
    """Тест 3: На главной странице есть заголовок 'Библиотека'."""
    response = client.get("/")
    assert "Библиотека" in response.text
