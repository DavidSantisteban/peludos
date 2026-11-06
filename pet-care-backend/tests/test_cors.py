"""CORS: cabeceras que permiten al frontend Angular (localhost:4200) llamar a la API."""
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import pytest

from app.database import Base, get_db
from app.main import app


engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)
client = TestClient(app)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def _override_db():
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.pop(get_db, None)


def test_preflight_de_origen_permitido():
    """Peticion OPTIONS del dev-server de Angular: respuesta con cabeceras CORS."""
    response = client.options(
        "/health",
        headers={
            "Origin": "http://localhost:4200",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        },
    )
    assert response.status_code == 200, response.text
    assert response.headers["access-control-allow-origin"] == "http://localhost:4200"
    assert "authorization" in response.headers["access-control-allow-headers"]
    assert "GET" in response.headers["access-control-allow-methods"]


def test_preflight_de_origen_no_permitido():
    """Un origen ajeno no recibe la cabecera allow-origin: el navegador lo bloquea."""
    response = client.options(
        "/health",
        headers={
            "Origin": "http://sitio-malicioso.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_request_con_origen_permitido_recibe_cabecera():
    response = client.get("/health", headers={"Origin": "http://localhost:4200"})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:4200"


def test_origen_127_es_permitido():
    """El dev-server de Angular tambien escucha en 127.0.0.1."""
    response = client.get("/health", headers={"Origin": "http://127.0.0.1:4200"})
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:4200"
