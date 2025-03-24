from contextlib import asynccontextmanager
from typing import Annotated, List

import sqlalchemy
from fastapi import Body, FastAPI, HTTPException, status
from fastapi.params import Depends
from sqlalchemy.exc import NoResultFound
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from fastapi_proj import models, schemas
from fastapi_proj.database import engine, get_async_session

db_dependency = Depends(get_async_session)
body = Body(
    ...,
    description="Data for new recipes",
    examples=[
        {
            "name": "Pasta Carbonara",
            "cooking_time": "30",
            "ingredients": "Pasta, eggs, cheese",
            "description": "A classic Italian dish.",
        }
    ],
)


# Определение lifespan для создания и закрытия соединения с базой данных
@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(models.Recipes.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(
    title="RecipesAPI",
    description="API for managing the recipes book",
    lifespan=lifespan,
)


@app.get(
    "/recipes",
    response_model=List[schemas.RecipeOut],
    description="Get all recipes from DB, "
    "sorted by the number of views and cooking time",
    name="get all recipes",
)
async def all_recipes(
    db: Annotated[AsyncSession, db_dependency],
) -> List[schemas.RecipeOut]:

    res = await db.execute(
        select(
            models.Recipes.name,
            models.Recipes.count_search,
            models.Recipes.cooking_time,
        ).order_by(
            models.Recipes.count_search.desc(),
            models.Recipes.cooking_time.asc(),  # noqa: E501
        )
    )
    recipes = res.all()
    if not recipes:
        return []
    return [
        schemas.RecipeOut(
            name=recipe[0], count_search=recipe[1], cooking_time=recipe[2]
        )
        for recipe in recipes
    ]


@app.get(
    "/recipes/{recipe_id}",
    response_model=schemas.RecipeId,
    description=" Get a recipe by ID",
    name="get a recipe by ID",
)
async def single_recipe(
    recipe_id: int, db: Annotated[AsyncSession, db_dependency]
) -> schemas.RecipeId:
    try:
        res = await db.execute(
            select(models.Recipes).where(models.Recipes.id == recipe_id)
        )
        recipe_data = res.scalar_one()
        recipe_data.count_search += 1  # type: ignore
        db.add(recipe_data)
        await db.commit()
        await db.refresh(recipe_data)

        return schemas.RecipeId(
            name=str(recipe_data.name),
            cooking_time=str(recipe_data.cooking_time),
            ingredients=str(recipe_data.ingredients),
            description=str(recipe_data.description),
            count_search=int(recipe_data.count_search),
        )
    except NoResultFound:
        raise HTTPException(status_code=404, detail="Recipe not found")


@app.post(
    "/recipes",
    response_model=schemas.RecipeIn,
    description=" Create a new recipe",
    name="create a new recipe",
    status_code=status.HTTP_201_CREATED,
)
async def add_recipe(
    db: Annotated[AsyncSession, db_dependency],
    recipe: schemas.RecipeIn = body,
) -> models.Recipes:
    try:
        new_recipe = models.Recipes(
            name=recipe.name,
            cooking_time=recipe.cooking_time,
            ingredients=recipe.ingredients,
            description=recipe.description,
        )
        db.add(new_recipe)
        await db.commit()
        await db.refresh(new_recipe)

        return new_recipe
    except sqlalchemy.exc.IntegrityError:
        raise HTTPException(
            status_code=400, detail="Recipe with this name already exists"
        )
