from dotenv import load_dotenv
from fastapi import FastAPI
import redis.asyncio as redis
from sqlalchemy import select

from api.server import app
import pytest
import pytest_asyncio
import os
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from fastapi.testclient import TestClient
from httpx import AsyncClient, ASGITransport

from db.base import Base
from db.models import User, HandHistory

from db.session import get_db
from services import room_service
from services.room_service import RoomService
from core.models import Card

load_dotenv()
SQLALCHEMY_TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", 
                                        "postgresql+asyncpg:"
                                        "//localhost:5433/poker_test")

@pytest_asyncio.fixture
async def db_engine():
    #Создание подключения к базе данных (например, SQLite)
    engine = create_async_engine(SQLALCHEMY_TEST_DATABASE_URL)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()

@pytest_asyncio.fixture 
async def session_factory(db_engine):

     
    yield async_sessionmaker(db_engine, expire_on_commit=False)

@pytest_asyncio.fixture
async def redis_client():
    r = redis.from_url("redis://localhost:6380/1", decode_responses=True)
    
    await r.flushdb()
    yield r
    await r.flushdb()

    await r.aclose()

@pytest_asyncio.fixture
async def room_service(redis_client, session_factory):
    service = RoomService(session_factory=session_factory)
    service.redis = redis_client
    yield service

@pytest_asyncio.fixture    
async def client(session_factory):
    
    async def overrides_get_db():
        async with session_factory() as session:  
            yield session
    app.dependency_overrides[get_db] = overrides_get_db

    async with AsyncClient(transport=ASGITransport(app=app), 
                           base_url = "http://test") as ac:
        yield ac
    app.dependency_overrides.clear()

@pytest.mark.asyncio
async def test_post_api_login(client):

    #*• Цель: Проверить идемпотентность входа и 
    #* создание нового аккаунта.
    #*• Сценарий 1 (Новый игрок): Отправить POST /api/login с 
    #*{"username": "alice"}. Проверить HTTP-статус 200, 
    #*наличие числового id, совпадение username == "alice" и 
    #*стартовый balance == 1000.
    user_data = {"username": "alice"}
    response = await client.post("/api/login", json=user_data)
    data = response.json()
    assert response.status_code == 200

    assert isinstance(data["id"], int) == True
    assert data["username"] == "alice"
    assert data["balance"] == 1000

    response2 = await client.post("/api/login", json=user_data)
    data2 = response2.json()

    assert data2["id"] == data["id"]


@pytest.mark.asyncio
async def test_seat_player_and_duplicate_protection(client, room_service, session_factory):
    #* Попыька посадить одного игрока за оба места
    data1 = {"username": "alice"}
    response1 = await client.post("/api/login", json=data1)
    data2 = {"username": "bob"}
    response2 = await client.post("/api/login", json=data2)
    userdata1 = response1.json()
    alice_id = userdata1["id"] 

    userdata2 = response2.json()
    bob_id = userdata2["id"] 


    table_id = "table_seat_test"
    await room_service.create_table(table_id = table_id)
    await room_service.seat_player(table_id = table_id, 
                          player_idx = 0, user_id = alice_id)

    with pytest.raises(ValueError):
        await room_service.seat_player(table_id = table_id, 
                                  player_idx = 1, user_id = alice_id)

    await room_service.seat_player(table_id = table_id, 
                              player_idx = 1, user_id = bob_id)

    table = await room_service.get_table(table_id)

    assert table.players[0].user_id == alice_id
    assert table.players[1].user_id == bob_id

@pytest.mark.asyncio
async def test_showdown_persists_history_and_balance(client, room_service, session_factory):
    data1 = {"username": "alice"}
    response1 = await client.post("/api/login", json=data1)
    data2 = {"username": "bob"}
    response2 = await client.post("/api/login", json=data2)
    userdata1 = response1.json()
    alice_id = userdata1["id"] 

    userdata2 = response2.json()
    bob_id = userdata2["id"] 


    table_id = "table_fold_test" 
    await room_service.create_table(table_id = table_id)
    await room_service.seat_player(table_id = table_id, 
                            player_idx = 0, user_id = alice_id)

    with pytest.raises(ValueError):
        await room_service.seat_player(table_id = table_id, 
                                    player_idx = 1, user_id = alice_id)

    await room_service.seat_player(table_id = table_id, 
                                player_idx = 1, user_id = bob_id) 

    await room_service.start_hand("table_fold_test")
    table = await room_service.get_table("table_fold_test")
    acting_idx = table.current_turn_idx
    winner_idx = 1 - acting_idx
    await room_service.process_action("table_fold_test", acting_idx,
                                      "fold")

    async with session_factory() as session:
        result = await session.execute(select(HandHistory))
        record = result.scalar_one()
        table_after = await room_service.get_table("table_fold_test")

    assert record.table_id == "table_fold_test"
    assert record.player0_id == alice_id
    assert record.player1_id == bob_id
    assert record.winner_id == table_after.players[winner_idx].user_id
    assert record.board == []
    assert record.finished_at is not None 

@pytest.mark.asyncio
async def test_hand_split_pot_persists_null_winner(client, room_service, session_factory):
    data1 = {"username": "alice"}
    response1 = await client.post("/api/login", json=data1)
    data2 = {"username": "bob"}
    response2 = await client.post("/api/login", json=data2)
    userdata1 = response1.json()
    alice_id = userdata1["id"] 

    userdata2 = response2.json()
    bob_id = userdata2["id"]

    table_id = "table_split_test"  
    await room_service.create_table(table_id = table_id)
    await room_service.seat_player(table_id = table_id, 
                                    player_idx = 0, user_id = alice_id)
        
    with pytest.raises(ValueError):
        await room_service.seat_player(table_id = table_id, 
                                    player_idx = 1, user_id = alice_id)

    await room_service.seat_player(table_id = table_id, 
                                player_idx = 1, user_id = bob_id)

    await room_service.start_hand("table_split_test")
    table = await room_service.get_table("table_split_test")
    acting_idx = table.current_turn_idx
    await room_service.process_action("table_split_test", acting_idx,
                                          "call")
    
    await room_service.process_action("table_split_test", 1 - acting_idx,
                                              "check")
    #* Флоп
    await room_service.process_action("table_split_test", 1 - acting_idx,
                                              "check")
    
    await room_service.process_action("table_split_test", acting_idx,
                                                  "check")
    
    await room_service.process_action("table_split_test", 1 - acting_idx,
                                                  "check")
   
    await room_service.process_action("table_split_test", acting_idx,
                                                      "check")
    
    table = await room_service.get_table("table_split_test")
    table.players[0].cards = [Card(2, "♥"), Card(3, "♥")]
    table.players[1].cards = [Card(4, "♦"), Card(5, "♦")]
    table.board = [Card(10, "♠"),Card(11, "♠"), Card(12, "♠"), Card(13, "♠"), Card(14, "♠")]

    await room_service._save_table("table_split_test", table)
    
    await room_service.process_action("table_split_test", 1 - acting_idx,
                                                      "check")
                                                     
    await room_service.process_action("table_split_test", acting_idx,
                                                          "check")

    async with session_factory() as session:
        result = await session.execute(select(HandHistory))
        record = result.scalar_one()
    assert record.winner_id is None
    assert len(record.board) == 5

    
    

    
    

    




