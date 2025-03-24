from sqlalchemy import Column, Integer, String

from fastapi_proj.database import Base


class Recipes(Base):
    __tablename__ = "recipes"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True)
    ingredients = Column(String, nullable=False)
    description = Column(String, nullable=False)
    count_search = Column(Integer, default=0)
    cooking_time = Column(String, nullable=False)

    def __repr__(self):
        return {
            "id recipes": self.id,
            "name": self.name,
            "ingredients": self.ingredients,
            "description": self.description,
            "count_search": self.count_search,
            "cooking_time": self.cooking_time,
        }
