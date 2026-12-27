
import asyncio
import time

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
    test_table = await service.create_table("test_room")
    test_table = await service.get_table("test_room")
    player_idx = test_table.dealer_idx
    await service.start_hand("test_room")
    await service.process_action("test_room", 
                                player_idx, 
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


##############################################
#* (проверка записи и удаления из ZSET)
##############################################
@pytest.mark.asyncio
async def test_timer_lifecycle_in_zset(service):
    test_table = await service.create_table("test_room") 
    await service.start_hand("test_room")
    await asyncio.sleep(0.05)

    score = await service.redis.zscore("active_timers", "test_room")
    assert score > time.time()

    #* Реализовать проверку, что таймер для след игрока, 
    #* больше, чем для того, что уже сделал ход
    player_idx = test_table.dealer_idx
    old_score = await service.redis.zscore("active_timers", "test_room")
    await service.process_action("test_room", 
                                player_idx, 
                                action = "call")
    
    new_score = await service.redis.zscore("active_timers", "test_room")
    await service.process_action("test_room", 
                                    (player_idx + 1) % 2, 
                                    action = "fold")

    assert await service.redis.zscore("active_timers", "test_room") is None
    
    assert new_score >= old_score
    #1798314511.9106476
    #1798314540.8956482

     

##############################################
#* (проверка срабатывания воркера при просрочке)
##############################################
@pytest.mark.asyncio
async def test_worker_auto_fold_on_timeout(service):
    table = await service.create_table("timeout_room")
    service.turn_timeout = 1
    await service.start_hand("timeout_room")
    await asyncio.sleep(1.1)

    worker_task = asyncio.create_task(service.run_timer_worker())
    await asyncio.sleep(0.2)    
    worker_task.cancel()
    await asyncio.gather(worker_task, return_exceptions = True)
    
    state_table = await service.get_table("timeout_room")
    
    assert state_table.stage == "SHOWDOWN"
    assert state_table.pot == 0
    assert state_table.players[state_table.current_turn_idx].stack == 1990
    assert state_table.players[(state_table.current_turn_idx + 1) % 2].stack == 2010


##############################################
#* (проверка рассылки обратного отсчёта)
##############################################
@pytest.mark.asyncio
async def test_workers_send_timers_ticks(service):
    ticks = []
    async def fake_tick(table_id, rest_time):
        ticks.append((table_id, rest_time)) 

    service.on_timer_tick =  fake_tick

    await service.create_table("timer_room") 
    await service.start_hand("timer_room")

    worker_task = asyncio.create_task(service.run_timer_worker())
    await asyncio.sleep(0.2)    
    worker_task.cancel()
    await asyncio.gather(worker_task, return_exceptions = True)

    assert len(ticks) >= 1
    assert ticks[0] == ("timer_room", 29)




    