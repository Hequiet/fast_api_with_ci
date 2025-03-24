from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = "sqlite+aiosqlite:///./recipes_book.db"

Base = declarative_base()

engine = create_async_engine(DATABASE_URL, echo=False)
# expire_on_commit=False will prevent attributes from being expired
# after commit.
async def get_async_session():
    async_session = sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with async_session() as session:
        yield session


