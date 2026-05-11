import pytest
import pytest_asyncio
import app.core.rate_limiter as rate_limiter_module
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.main import app
from app.core.database import Base, get_db

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)

TestSessionLocal = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def override_get_db():
    async with TestSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


@pytest_asyncio.fixture(autouse=True, scope="session")
async def disable_rate_limiting():
    rate_limiter_module.TESTING = True
    yield
    rate_limiter_module.TESTING = False


@pytest_asyncio.fixture(scope="function", autouse=True)
async def setup_database():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(scope="function")
async def client():
    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture(scope="function")
async def registered_user(client: AsyncClient):
    response = await client.post("/auth/register", json={
        "email": "test@techend.com",
        "username": "testuser",
        "password": "SecurePass1"
    })
    return response.json()


@pytest_asyncio.fixture(scope="function")
async def auth_token(client: AsyncClient):
    await client.post("/auth/register", json={
        "email": "test@techend.com",
        "username": "testuser",
        "password": "SecurePass1"
    })
    response = await client.post("/auth/login", json={
        "email": "test@techend.com",
        "password": "SecurePass1"
    })
    return response.json()["access_token"]