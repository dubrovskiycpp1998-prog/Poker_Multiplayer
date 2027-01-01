#* настройка подключения
import os
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://localhost:5432")

#Создание подключения к базе данных (например, SQLite)
engine = create_async_engine(SQLALCHEMY_DATABASE_URL)

#Создание сессии для работы с данными
AsyncSessionLocal = async_sessionmaker(bind=engine, 
                                    class_=AsyncSession, 
                                    expire_on_commit=False)

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session

