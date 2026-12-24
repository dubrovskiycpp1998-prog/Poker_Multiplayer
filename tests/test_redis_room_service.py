
import asyncio

import pytest
import pytest_asyncio
import redis.asyncio as redis

from core.models import Player
from core.table import PokerTable
from services.room_service import RoomService

@pytest_asyncio.fixture
async def service():
    redis_client = redis.from_url("redis://localhost:6379/1", decode_responses=True)
    service = RoomService()
    service.redis = redis_client
    
    yield service
    
    for task in service.timers.values():
        if task != None and not task.done() and task is not asyncio.current_task():
            task.cancel()
    await redis_client.flushdb()
    await redis_client.aclose()
    
@pytest.mark.asyncio
async def test_create_and_get_table(service):
    
    poker_table = await service.create_table("table_room")
    assert poker_table.stage == "WAITING"
    assert len(poker_table.players) == 2
    fetched_table = await service.get_table("table_room")
    assert fetched_table.players[0].stack == fetched_table.players[1].stack == 2000
    assert await service.redis.ttl("table:table_room") > 0

@pytest.mark.asyncio
async def test_state_persists_across_service_restart(service):
    table = await service.create_table("test_room")
    table = await service.get_table("test_room")
    player_idx = table.current_turn_idx
    await service.start_hand("test_room")
    await service.process_action("test_room", 
                                 player_idx = 0, 
                                 action = "call")
    new_service = RoomService()
    new_service.redis = service.redis
    restored_table = await service.get_table("test_room")
    assert restored_table.pot == 40
    assert restored_table.players[0].stack == 1980

@pytest.mark.asyncio
async def test_get_nonexistent_table_raises_error(service):
    with pytest.raises(ValueError):
            await service.get_table("unknown_room")

    