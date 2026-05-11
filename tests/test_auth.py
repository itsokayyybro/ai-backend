import pytest
from httpx import AsyncClient


class TestRegister:
    async def test_register_success(self, client: AsyncClient):
        response = await client.post("/auth/register", json={
            "email": "om@techend.com",
            "username": "omesh",
            "password": "SecurePass1"
        })
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "om@techend.com"
        assert data["username"] == "omesh"
        assert "hashed_password" not in data
        assert "id" in data

    async def test_register_duplicate_email(
        self,
        client: AsyncClient,
        registered_user: dict
    ):
        response = await client.post("/auth/register", json={
            "email": "test@techend.com",
            "username": "different",
            "password": "SecurePass1"
        })
        assert response.status_code == 400
        assert response.json()["code"] == "BAD_REQUEST"

    async def test_register_invalid_email(self, client: AsyncClient):
        response = await client.post("/auth/register", json={
            "email": "notanemail",
            "username": "om",
            "password": "SecurePass1"
        })
        assert response.status_code == 422
        assert response.json()["code"] == "VALIDATION_ERROR"

    async def test_register_weak_password(self, client: AsyncClient):
        response = await client.post("/auth/register", json={
            "email": "om@techend.com",
            "username": "om",
            "password": "weak"
        })
        assert response.status_code == 422

    async def test_register_hides_password(self, client: AsyncClient):
        response = await client.post("/auth/register", json={
            "email": "om@techend.com",
            "username": "om",
            "password": "SecurePass1"
        })
        assert "password" not in response.json()
        assert "hashed_password" not in response.json()


class TestLogin:
    async def test_login_success(
        self,
        client: AsyncClient,
        registered_user: dict
    ):
        response = await client.post("/auth/login", json={
            "email": "test@techend.com",
            "password": "SecurePass1"
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    async def test_login_sets_cookie(
        self,
        client: AsyncClient,
        registered_user: dict
    ):
        response = await client.post("/auth/login", json={
            "email": "test@techend.com",
            "password": "SecurePass1"
        })
        assert "refresh_token" in response.cookies

    async def test_login_wrong_password(
        self,
        client: AsyncClient,
        registered_user: dict
    ):
        response = await client.post("/auth/login", json={
            "email": "test@techend.com",
            "password": "WrongPass1"
        })
        assert response.status_code == 401
        assert response.json()["code"] == "UNAUTHORIZED"

    async def test_login_wrong_email(self, client: AsyncClient):
        response = await client.post("/auth/login", json={
            "email": "nobody@techend.com",
            "password": "SecurePass1"
        })
        assert response.status_code == 401

    async def test_login_same_error_for_wrong_email_and_password(
        self,
        client: AsyncClient,
        registered_user: dict
    ):
        wrong_password = await client.post("/auth/login", json={
            "email": "test@techend.com",
            "password": "WrongPass1"
        })
        wrong_email = await client.post("/auth/login", json={
            "email": "nobody@techend.com",
            "password": "SecurePass1"
        })
        assert wrong_password.json()["message"] == wrong_email.json()["message"]


class TestProtectedRoutes:
    async def test_me_with_valid_token(
        self,
        client: AsyncClient,
        auth_token: str
    ):
        response = await client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "test@techend.com"

    async def test_me_without_token(self, client: AsyncClient):
        response = await client.get("/auth/me")
        assert response.status_code == 401

    async def test_me_with_fake_token(self, client: AsyncClient):
        response = await client.get(
            "/auth/me",
            headers={"Authorization": "Bearer faketoken123"}
        )
        assert response.status_code == 401

    async def test_me_hides_sensitive_data(
        self,
        client: AsyncClient,
        auth_token: str
    ):
        response = await client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        data = response.json()
        assert "hashed_password" not in data
        assert "password" not in data