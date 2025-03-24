from pydantic import BaseModel, Field, ConfigDict


class RecipeId(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    name: str = Field(..., description='Name of the recipe')
    cooking_time: str = Field(..., description='Cooking time of the recipe in minutes')
    ingredients: str = Field(..., description='Ingredients of the recipe')
    description: str = Field(..., description='Description of the recipe')
    count_search: int = Field(..., description='Number of times the recipe was searched')


class RecipeOut(BaseModel):
    name: str = Field(..., description='Name of the recipe')
    count_search: int = Field(..., description='Count of search')
    cooking_time: str = Field(..., description='Cooking time of the recipe in minutes')
    model_config = ConfigDict(from_attributes=True)

class RecipeIn(BaseModel):
    name: str = Field(..., description='Name of the recipe')
    cooking_time: str = Field(..., description='Cooking time of the recipe in minutes')
    ingredients: str = Field(..., description='Ingredients of the recipe')
    description: str = Field(..., description='Description of the recipe')
    model_config = ConfigDict(from_attributes=True)