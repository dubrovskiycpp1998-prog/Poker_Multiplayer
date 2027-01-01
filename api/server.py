"""
Точка сборки (Composition Root) и транспортный вход: 
здесь создаются экземпляры сервисов, связываются их события 
(коллбэки) и принимаются реальные запросы от браузера.

 Импорты: 
    Здесь решается главная архитектурная задача — 
    избежать циклических импортов и не смешивать игровую логику 
    с сетью:
    app = FastAPI(), room_service = RoomService(), 
    manager = ConnectionManager():
    создаются единственные экземпляры 
    (синглтоны на время жизни процесса) приложения, 
    игрового контроллера и менеджера сокетов.

"""

import asyncio
from sqlalchemy import select
from fastapi import Depends, FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import redis.asyncio as redis
import os


from api.ws_manager import ConnectionManager
from db.models import User
from db.session import get_db
from schemas.users import LoginRequest, UserResponse
from services.room_service import RoomService
from sqlalchemy.ext.asyncio import AsyncSession
from db.session import engine, AsyncSessionLocal


@asynccontextmanager
async def lifespan(app: FastAPI):
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
    redis_client = redis.from_url(redis_url, decode_responses = True)

    worker_task = None
    try:
        await redis_client.ping() 
        room_service.redis = redis_client
        worker_task = asyncio.create_task(room_service.run_timer_worker())

        yield
        
    except Exception as e:
        raise ValueError(f"Произошла ошибка {e}")
    
    finally:
        if worker_task is not None:
            worker_task.cancel()
            await asyncio.gather(worker_task, return_exceptions = True)
        await redis_client.aclose()
        await engine.dispose()
    

app = FastAPI(lifespan=lifespan)

room_service = RoomService(session_factory = AsyncSessionLocal)
manager = ConnectionManager()



async def notify_players(table_id: str):
    """
    Функция переходник

    Args:
        table_id (str): Конкретный стол
    """
    await manager.broadcast_state(table_id, room_service)

#* внедрение коллбэков. 
#* Мы «подписываем» ConnectionManager на события RoomService
#* Теперь RoomService может дергать рассылку в сеть, 
#* даже не импортируя ConnectionManager
#* Также с room_service.on_timer_tick = notify_timer
room_service.on_state_changed = notify_players

async def notify_timer(table_id: str, rest_time: int):
    """
    Функция переходник

    Args:
        table_id (str): Конкретный стол
        rest_time (int): Оставшееся время
    """
    await manager.broadcast_timer(table_id, rest_time)

room_service.on_timer_tick = notify_timer


@app.websocket("/ws/{table_id}/{player_idx}")
async def get_websocket(websocket: WebSocket, table_id: str, 
                        player_idx: int, user_id: int):

    
    """
    Жизненный цикл подключения

    Args:
        websocket (WebSocket): Конкретный сокет
        table_id (str): Конкретный стол
        player_idx (int): Конкретный игрок

    """
    #* await manager.connect(...) — пытается принять сокет.
    await manager.connect(table_id, player_idx, websocket)

    #* Важная проверка
    #* Если manager.connect отклонил подключение 
    #* (например, место уже занято или player_idx = 5) 
    #* и закрыл сокет с кодом 1008, эта проверка не пускает код дальше, 
    #* чтобы не создавать лишний стол и не висеть в бесконечном цикле.
    if player_idx not in manager.active_connections.get(table_id, {}):
        return
    
    #* room_service.create_table(table_id) — создает стол 
    #* (или ничего не делает, если первый игрок его уже создал).
    await room_service.create_table(table_id)

    try:
        await room_service.seat_player(table_id, player_idx, user_id)
    except ValueError as e:
        await manager.send_error(table_id, player_idx, 
                           str(e))
        manager.disconnect(table_id, player_idx)
        await websocket.close(code = 1008)
        return
        

    #*как только за стол сел второй игрок, 
    #* автоматически начинается первая раздача
    #* if room_service.get_table(table_id) проверка, что статус стола равен waiting
    if len(manager.active_connections.get(table_id, {})) == 2 and ((await room_service.get_table(table_id)).stage) in ("WAITING", "SHOWDOWN"):
        await room_service.start_hand(table_id)

    #*отправляет актуальное состояние стола обоим 
    #* (или первому ожидающему).
    await manager.broadcast_state(table_id, room_service)

    try:
        while True:
            #* Корутина «засыпает» и ждет, пока клиент пришлет 
            #* JSON по сокету (не блокируя других игроков).
            data = await websocket.receive_json()


            #* Внутренний try ... except Exception as e: 
            #* ловит внутренние игровые ошибки
            #* критически важен! Если игрок прислал битую команду 
            #* или сходил не в свой ход (ValueError из RoomService), 
            #* внутренний except перехватит ошибку и отправит её игроку 
            #* через manager.send_error(...), 
            #* не разрывая при этом WebSocket-соединение. 
            #* Без внутреннего try любая игровая ошибка выкидывала бы игрока 
            #* со стола.
            try:
                msg_type = data.get("type")
                if msg_type == "start_hand":
                    await room_service.start_hand(table_id)
                    await manager.broadcast_state(table_id, room_service)
                elif msg_type == "action":
                    action = data.get("action")
                    amount = data.get("amount", 0)
                    await room_service.process_action(table_id, player_idx, action, amount)
                else:
                    raise ValueError("Неизвестный тип команды")
                
            except Exception as e:
                await manager.send_error(table_id, player_idx, str(e))
    #* Разрыв соединения (except WebSocketDisconnect:)
    #* Когда игрок закрывает вкладку или теряет интернет, receive_json() 
        #* выбрасывает системное исключение WebSocketDisconnect

    #* Внешний блок except ловит его и вызывает manager.disconnect(...), 
        #* освобождая место за столом.
    except WebSocketDisconnect:
        manager.disconnect(table_id, player_idx)


@app.get("/")
def read_root():
    """
    при открытии корня сайта отдает главный HTML-файл интерфейса 
    (static/index.html).

    """    
    return FileResponse("static/index.html")

#* подключает папку static, чтобы браузер мог загружать из нее 
    #* JS-скрипты и CSS-стили.
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.post("/api/login", response_model = UserResponse)
async def post_login(payload: LoginRequest, 
               db: AsyncSession = Depends(get_db)):

    result = await db.execute(select(User).
                            where(User.username == payload.username))

    user = result.scalar_one_or_none()

    if user is None:
        user = User(username = payload.username, balance = 1000)

        db.add(user)

        await db.commit()

        await db.refresh(user)

    return user



    



    

    
