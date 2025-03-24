import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from fastapi_proj import models
from fastapi_proj.main import app, get_async_session

TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"
test_engine = create_async_engine(TEST_DATABASE_URL)

TestingSessionLocal = sessionmaker(
    bind=test_engine, class_=AsyncSession, expire_on_commit=False
)  # type: ignore


@pytest.fixture(scope="function", autouse=True)
async def test_db():
    async with test_engine.begin() as conn:
        await conn.run_sync(models.Recipes.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(models.Recipes.metadata.drop_all)


@pytest.fixture(scope="function")
def client(test_db):

    def override_get_async_session():
        async def _get_test_db():
            async with TestingSessionLocal() as session:
                yield session

        return _get_test_db

    app.dependency_overrides[get_async_session] = override_get_async_session()
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_create_recipe(client):
    """Тест создания рецепта"""
    recipe_data = {
        "name": "Pasta Carbonara",
        "cooking_time": "30",
        "ingredients": "Pasta, eggs, cheese",
        "description": "A classic Italian dish.",
    }

    response = client.post("/recipes", json=recipe_data)
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == recipe_data["name"]
    assert data["cooking_time"] == recipe_data["cooking_time"]
    assert data["ingredients"] == recipe_data["ingredients"]
    assert data["description"] == recipe_data["description"]


@pytest.mark.asyncio
async def test_get_all_recipes(client):
    """Тест получения всех рецептов"""
    # Добавляем тестовые данные
    async with TestingSessionLocal() as session:
        new_recipe = models.Recipes(
            name="Test Recipe",
            cooking_time=20,
            ingredients="Test ingredients",
            description="Test description",
        )
        session.add(new_recipe)
        await session.commit()

    response = client.get("/recipes")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1  # Проверяем, что хотя бы один рецепт присутствует


@pytest.mark.asyncio
async def test_get_single_recipe(client):
    """Тест получения одного рецепта по ID"""
    # Добавляем тестовый рецепт
    async with TestingSessionLocal() as session:
        new_recipe = models.Recipes(
            name="Test Recipe",
            cooking_time="20",
            ingredients="Test ingredients",
            description="Test description",
        )
        session.add(new_recipe)
        await session.commit()
        await session.refresh(new_recipe)

    response = client.get(f"/recipes/{new_recipe.id}")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Test Recipe"
    assert data["cooking_time"] == "20"
    assert data["ingredients"] == "Test ingredients"
    assert data["description"] == "Test description"


@pytest.mark.asyncio
async def test_get_nonexistent_recipe(client):
    """Тест получения несуществующего рецепта"""
    response = client.get("/recipes/9999")
    assert response.status_code == 404
    assert response.json() == {"detail": "Recipe not found"}


@pytest.mark.asyncio
async def test_update_view_count(client):
    """Тест увеличения счетчика просмотров"""
    # Добавляем тестовый рецепт
    async with TestingSessionLocal() as session:
        new_recipe = models.Recipes(
            name="Test Recipe",
            cooking_time="20",
            ingredients="Test ingredients",
            description="Test description",
        )
        session.add(new_recipe)
        await session.commit()
        await session.refresh(new_recipe)

    # Получаем рецепт и проверяем счетчик просмотров
    response = client.get(f"/recipes/{new_recipe.id}")
    assert response.status_code == 200
    data = response.json()
    assert data["count_search"] == 1  # Счетчик должен увеличиться на 1
