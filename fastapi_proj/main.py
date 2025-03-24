from contextlib import asynccontextmanager
from typing import List

import sqlalchemy
from fastapi import FastAPI, HTTPException, Body, status
from fastapi.params import Depends
from sqlalchemy import update
from sqlalchemy.exc import NoResultFound
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

import schemas
import models
from database import engine, get_async_session


# Определение lifespan для создания и закрытия соединения с базой данных
@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(models.Recipes.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(title='RecipesAPI',
              description='API for managing the recipes book',
              lifespan=lifespan)


@app.get("/recipes",
         response_model=List[schemas.RecipeOut],
         description=' Get all recipes from DB, sorted by the number of views and cooking time',
         name='get all recipes'
         )
async def all_recipes(db: AsyncSession = Depends(get_async_session)) -> List[schemas.RecipeOut]:
    res = await db.execute(select(models.Recipes.name,
                                       models.Recipes.count_search,
                                       models.Recipes.cooking_time).order_by(models.Recipes.count_search.desc(),
                                                                             models.Recipes.cooking_time.asc()))
    recipes = res.all()
    if not recipes:
        return []
    recipes_list = [schemas.RecipeOut(name=recipe[0], count_search=recipe[1], cooking_time=recipe[2])
                    for recipe in recipes]
    return recipes_list


@app.get("/recipes/{recipe_id}",
         response_model=schemas.RecipeId,
         description=' Get a recipe by ID',
         name='get a recipe by ID'
         )
async def single_recipe(recipe_id, db: AsyncSession = Depends(get_async_session)) -> schemas.RecipeId:
    try:
        res = await db.execute(select(models.Recipes)
                                    .where(models.Recipes.id == recipe_id))
        recipe_data = res.scalar_one()
        recipe_data.count_search += 1
        db.add(recipe_data)
        await db.commit()
        await db.refresh(recipe_data)
        recipe_dict = schemas.RecipeId(name=recipe_data.name,
                                       cooking_time=recipe_data.cooking_time,
                                       ingredients=recipe_data.ingredients,
                                       description=recipe_data.description,
                                       count_search=recipe_data.count_search)
        return recipe_dict
    except NoResultFound:
        raise HTTPException(status_code=404, detail="Recipe not found")


@app.post("/recipes",
          response_model=schemas.RecipeIn,
          description=' Create a new recipe',
          name='create a new recipe',
        status_code=status.HTTP_201_CREATED
          )
async def add_recipe(recipe: schemas.RecipeIn = Body(...,
                                                     description='Data for new recipes',
                                                     examples={
                                                         "name": "Pasta Carbonara",
                                                         "cooking_time": "30",
                                                         "ingredients": "Pasta, eggs, cheese",
                                                         "description": "A classic Italian dish."
                                                     }
                                                     ),
                     db: AsyncSession = Depends(get_async_session)) -> models.Recipes:
    try:
        new_recipe = models.Recipes(name=recipe.name,
                                    cooking_time=recipe.cooking_time,
                                    ingredients=recipe.ingredients,
                                    description=recipe.description )
        db.add(new_recipe)
        await db.commit()
        await db.refresh(new_recipe)

        # async with session.begin():
        #     session.add(new_recipe)
        return new_recipe
    except sqlalchemy.exc.IntegrityError as e:
        raise HTTPException(status_code=400, detail='Recipe with this name already exists')

