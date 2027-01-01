import asyncio
import time

from core.table import PokerTable
from core.models import Player
from schemas.storage import TableSchema 

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from sqlalchemy import select
from db.models import User, HandHistory

class RoomService:
    """
        Управление столами и обработка ходов
        RoomService выступает связующим звеном (контроллером) 
        между чистой игровой логикой (PokerTable) и 
        асинхронным веб-слоем (WebSockets/таймеры)

        self.tables
        self.timers
        self.on_state_changed  
        self.on_timer_tick

    """

    def __init__(self, 
                 session_factory: async_sessionmaker[AsyncSession] | 
                 None = None):
        """
            Конструктор словарь tables, timers

            1. self.tables — словарь, где ключ — это ID стола 
            (строка, например "table_1"), 
            а значение — сам объект игры PokerTable. 
            Позволяет вести много столов одновременно.

            2. self.timers — словарь активных фоновых задач 
            (asyncio.Task) для каждого стола. 
            Нужен, чтобы иметь ссылку на запущенный таймер и 
            при необходимости его отменить (task.cancel()

            3. self.on_state_changed и self.on_timer_tick — 
            коллбэки (хуки). 
            Сам RoomService ничего не знает 
            о WebSocket-соединениях (чтобы не смешивать слои 
            архитектуры). Когда меняется состояние стола 
            или тикает таймер, сервис просто вызывает эти функции, 
            если снаружи (из server.py) в них передали обработчики.

        """
        self.session_factory = session_factory
        #self.tables: dict[str, PokerTable] = {}
        #self.timers: dict[str, asyncio.Task] = {}
        self.on_state_changed = None
        self.on_timer_tick = None
        self.redis = None
        self.timers_key = "active_timers"
        self.turn_timeout = 30
        self.table_ttl = 3600

        


    def _get_key(self, table_id: str) -> str:
        return f"table:{table_id}"

    async def _save_table(self, table_id: str, table: PokerTable) -> None:
        schema = TableSchema.from_domain(table)
        json_data = schema.model_dump_json()

        await self.redis.set(self._get_key(table_id), json_data, 
                             ex = self.table_ttl)

    #* Запуск/перезапуск таймера 
    async def _set_timer(self, table_id) -> None:
        deadline = time.time() + self.turn_timeout
        await self.redis.zadd(self.timers_key, {table_id: deadline})

    #* Остановка таймера 
    async def _clear_timer(self, table_id) -> None:
        await self.redis.zrem(self.timers_key, table_id)
        
    async def get_table(self, table_id: str) -> PokerTable:
        """ 
        get_table: 
        безопасно достает стол из словаря. 
        

        Args:
            table_id (str): ID стола, который достается из словаря

        Raises:
            ValueError: Если стола нет, выбрасывает ValueError, 
                который потом поймает FastAPI/WebSocket и отправит 
                клиенту как ошибку.

        Returns:
            PokerTable: Возвращает конкретное значение из словаря,
            которое принадлежит классу PokerTable
        """
        ####################################
        #Код 
        ####################################
        raw_data = await self.redis.get(self._get_key(table_id))
        if raw_data is None:
            raise ValueError(f"Стол {table_id} не создан")
        schema = TableSchema.model_validate_json(raw_data)
        return schema.to_domain()

################################################################################################
    async def create_table(self, table_id: str) -> PokerTable:
        """
        Проверяет, нет ли уже стола с таким ID 
        (идемпотентность — повторный вызов не перезапишет 
        существующий стол) Если нет создается стол на 2 стеками 2000

        Args:
            table_id (str): ID стола, который достается из словаря

        Returns:
            PokerTable: словарь self.tables[table_id]

        """
        ####################################
        #Код 
        ####################################
        raw_data = await self.redis.get(self._get_key(table_id))
        if raw_data is not None:
            return TableSchema.model_validate_json(raw_data).to_domain()
        else:
            #* Создание стола
            table = PokerTable([(Player("Player 0", 2000, user_id = None)), (Player("Player 1", 2000, user_id = None))])
            await self._save_table(table_id, table)
            return table

    async def seat_player(self, table_id: str, 
                          player_idx: int, user_id: int) -> None:
        table = await self.get_table(table_id)

        opponent = table.players[1 - player_idx]

        if opponent.user_id == user_id:
            raise ValueError("Вы уже сидите за этим столом")

        table.players[player_idx].user_id = user_id

        await self._save_table(table_id, table)


    async def process_action(self, table_id: str, player_idx: int, action: str, amount: int = 0) -> None:
        """
        Главный обработчик действий

        Args:
            table_id (str): Конкретный стол
            player_idx (int): Конкретный игрок
            action (str): Действие игрока
            amount (int, optional): Ставка, для рейза

        Raises:
            ValueError: Валидация: на завершенность раздачи
            ValueError: Валидация, если пытается сходить не тот игрок
        """
        table = await self.get_table(table_id)
        

        if table.stage == "SHOWDOWN":
            #*
            raise ValueError("Раздача уже завершена")

        #*Валидация, если пытается сходить не тот игрок
        if table.current_turn_idx != player_idx:
            raise ValueError("Сейчас не ваш ход")
        await self._clear_timer(table_id)

        
        #* Сброс старого таймера: так как игрок успел походить, 
        #* старая фоновая задача таймера больше не нужна. 
        #* Метод находит её в self.timers и отменяет 
        #* через task.cancel()
        
        

        #* Игровое действие: передает ход в чистую логику 
        #* table.handle_action(...)
        table.handle_action(action=action, amount=amount)
        await self._save_table(table_id, table)

        if table.stage == "SHOWDOWN" and self.session_factory is not None:
            p0 = table.players[0]
            p1 = table.players[1]

            if p0.user_id is not None and p1.user_id is not None:
                winner_id = table.player_winner.user_id if table.player_winner is not None else None

                board_cards = [str(card) for card in table.board]

                async with self.session_factory() as session:
                    async with session.begin():
                        hand_history = HandHistory(table_id = table_id, 
                                                player0_id = p0.user_id,
                                                player1_id = p1.user_id,
                                                winner_id = winner_id,
                                                pot = table.pot,
                                                board = board_cards) 
                        session.add(hand_history)

                        result = await session.execute(select(User).where(User.id.in_([p0.user_id, p1.user_id])))

                        for user in result.scalars():
                            if user.id == p0.user_id:
                                user.balance = p0.stack
                            else:
                                user.balance = p1.stack

        """
        Запуск нового таймера: если после этого хода раздача не 
        перешла в SHOWDOWN, запускается новая фоновая задача 
        asyncio.create_task(self.timer(...)) уже для 
        следующего игрока.

        """
        if table.stage != "SHOWDOWN":
            await self._set_timer(table_id)

        """
        Уведомление клиентов: вызывает await self.on_state_changed(table_id), 
        чтобы сервер разослал обновленный стол всем подключенным игрокам.

        """
        if self.on_state_changed is not None:
            await self.on_state_changed(table_id)
    

    async def start_hand(self, table_id: str):
        """
        Старт новой руки 

        Args:
            table_id (str): Конкретный стол
        """
        table = await self.get_table(table_id)
        """
        Перед раздачей новых карт страхуется и 
        отменяет старый таймер (если он вдруг висел от прошлой 
        раздачи)

        """
        
        """
        запускает новую раздачу в PokerTable и 
        ставит таймер первому ходящему игроку.
        """
        table.start_hand()
        await self._save_table(table_id, table)
        await self._set_timer(table_id)
        
    async def get_player_state(self, table_id: str, player_idx: int) -> dict:
        """
            проксирует запрос в PokerTable, 
            возвращая состояние стола глазами конкретного игрока 
            (со скрытыми картами оппонента).
        """
        table = await self.get_table(table_id)  
        return table.get_state_for_player(player_idx)

    """ 
    #* Функция таймера.
    #* Если игрок не сходил за 30 сек, то автофолд или авточек
    """
    #* Единый фоновый воркер
    ####################################################################
    async def run_timer_worker(self):
        try:
            while True:
                active = await self.redis.zrange(self.timers_key, 
                                                 0, 
                                                 -1, 
                                                 withscores = True)
                for table_id, deadline in active:
                    rest_time = max(0, int(deadline - time.time()))

                    if self.on_timer_tick and rest_time > 0:
                        await self.on_timer_tick(table_id, rest_time)
                
                expired_tables = await self.redis.zrangebyscore(self.timers_key, 0, time.time())

                for table_id in expired_tables:
                    removed = await self.redis.zrem(self.timers_key, table_id)
                    if removed == 0:
                        continue
                    try:
                        table = await self.get_table(table_id)
                        player_idx = table.current_turn_idx
                        player = table.players[player_idx]
                        #* Функция авточека или автофолда
                        if player.current_bet == table.current_max_bet:
                            
                            await self.process_action(table_id = table_id, player_idx = player_idx, action = "check")
                        else:
                            await self.process_action(table_id = table_id, player_idx = player_idx, action = "fold")
                    except Exception as e:
                        print(f"Ошибка обработки таймера для стола {table_id}: {e}")
                
                await asyncio.sleep(1)

        except asyncio.CancelledError:
            print ("Воркер таймеров остановлен")
    ####################################################################
      





        
            
    