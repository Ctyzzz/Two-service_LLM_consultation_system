import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.api import deps as deps_module
from app.db.base import Base
from app.main import app


@pytest.fixture
async def test_client():
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    testing_session_local = async_sessionmaker(engine, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async def override_get_db():
        async with testing_session_local() as session:
            yield session

    app.dependency_overrides[deps_module.get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

    app.dependency_overrides.clear()
    await engine.dispose()


@pytest.mark.asyncio
async def test_register_login_me_flow(test_client: AsyncClient) -> None:
    register_response = await test_client.post(
        "/auth/register",
        json={"email": "surname@email.com", "password": "strongpass123"},
    )
    assert register_response.status_code == 201

    login_response = await test_client.post(
        "/auth/login",
        data={"username": "surname@email.com", "password": "strongpass123"},
    )
    assert login_response.status_code == 200
    token = login_response.json()["access_token"]

    me_response = await test_client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_response.status_code == 200
    assert me_response.json()["email"] == "surname@email.com"


@pytest.mark.asyncio
async def test_negative_scenarios(test_client: AsyncClient) -> None:
    first_register = await test_client.post(
        "/auth/register",
        json={"email": "surname@email.com", "password": "strongpass123"},
    )
    assert first_register.status_code == 201

    duplicate_register = await test_client.post(
        "/auth/register",
        json={"email": "surname@email.com", "password": "strongpass123"},
    )
    assert duplicate_register.status_code == 409

    wrong_password_login = await test_client.post(
        "/auth/login",
        data={"username": "surname@email.com", "password": "wrongpass123"},
    )
    assert wrong_password_login.status_code == 401

    no_token_me = await test_client.get("/auth/me")
    assert no_token_me.status_code == 401

    invalid_token_me = await test_client.get(
        "/auth/me",
        headers={"Authorization": "Bearer definitely_not_a_valid_token"},
    )
    assert invalid_token_me.status_code == 401