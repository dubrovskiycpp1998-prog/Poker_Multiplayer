import asyncio

from core.table import PokerTable
from core.models import Player 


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

    def __init__(self):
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
        self.tables: dict[str, PokerTable] = {}
        self.timers: dict[str, asyncio.Task] = {}
        self.on_state_changed = None
        self.on_timer_tick = None
       

    def _get_table(self, table_id: str) -> PokerTable:
        """ 
        _get_table (нижнее подчеркивание в начале означает 
        «внутренний метод для своих»): 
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
        table = self.tables.get(table_id)
        if table is None:
            raise ValueError(f"Стол {table_id} не найден")
        return table
    
################################################################################################
    def create_table(self, table_id: str) -> PokerTable:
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
        if not table_id in self.tables:
            table = PokerTable([(Player("Player 0", 2000)), (Player("Player 1", 2000))])
            self.tables[table_id] = table
        return self.tables[table_id]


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
        table = self._get_table(table_id)
        

        if table.stage == "SHOWDOWN":
            #*
            raise ValueError("Раздача уже завершена")

        #*Валидация, если пытается сходить не тот игрок
        if table.current_turn_idx != player_idx:
            raise ValueError("Сейчас не ваш ход")

        
        #* Сброс старого таймера: так как игрок успел походить, 
        #* старая фоновая задача таймера больше не нужна. 
        #* Метод находит её в self.timers и отменяет 
        #* через task.cancel()
        
        task = self.timers.get(table_id)
        if task != None and not task.done():
            task.cancel()
        
        #* Игровое действие: передает ход в чистую логику 
        #* table.handle_action(...)
        table.handle_action(action=action, amount=amount)

        """
        Запуск нового таймера: если после этого хода раздача не 
        перешла в SHOWDOWN, запускается новая фоновая задача 
        asyncio.create_task(self.timer(...)) уже для 
        следующего игрока.

        """
        if table.stage != "SHOWDOWN":
            self.timers[table_id] = asyncio.create_task(self.timer(table_id, table.current_turn_idx))

        """
        Уведомление клиентов: вызывает await self.on_state_changed(table_id), 
        чтобы сервер разослал обновленный стол всем подключенным игрокам.

        """
        if self.on_state_changed is not None:
            await self.on_state_changed(table_id)
    

    def start_hand(self, table_id: str):
        """
        Старт новой руки 

        Args:
            table_id (str): Конкретный стол
        """
        table = self._get_table(table_id)
        """
        Перед раздачей новых карт страхуется и 
        отменяет старый таймер (если он вдруг висел от прошлой 
        раздачи)

        """
        task = self.timers.get(table_id)
        if task != None and not task.done():
            task.cancel()
        """
        запускает новую раздачу в PokerTable и 
        ставит таймер первому ходящему игроку.
        """
        table.start_hand()
        self.timers[table_id] = asyncio.create_task(self.timer(table_id, table.current_turn_idx))
        

    def get_player_state(self, table_id: str, player_idx: int) -> dict:
        """
            проксирует запрос в PokerTable, 
            возвращая состояние стола глазами конкретного игрока 
            (со скрытыми картами оппонента).
        """
        table = self._get_table(table_id)  
        return table.get_state_for_player(player_idx)

    """ 
    #* Функция таймера.
    #* Если игрок не сходил за 30 сек, то автофолд или авточек
    """
    async def timer(self, table_id: str, player_idx: int):
        """
        Работает параллельно остальному коду и не блокирует сервер

        Делает await asyncio.sleep(1) (в этот момент Python 
        отдает управление другим задачам

        Args:
            table_id (str): Берем конкретный стол
            player_idx (int): Конкетный игрок, чтобы знать у кого вызывать таймер
        """
        current_timer = 0
        max_timer = 30

        #* Привязка таймера к конкретному table_id
        table = self._get_table(table_id)
        player = table.players[player_idx]

        try:
            while True:

                current_timer += 1
                await asyncio.sleep(1)
                rest_time = max_timer - current_timer

                #* Каждую секунду дергает коллбэк on_timer_tick, 
                #* чтобы на фронтенде обновлялся обратный отсчет.
                if self.on_timer_tick:
                    await self.on_timer_tick(table_id, rest_time)
                print(f"У вас осталось времени: {rest_time}")

                if current_timer >= max_timer:
                    print("Время вышло")

                    #* Функция авточека или автофолда
                    if player.current_bet == table.current_max_bet:
                        
                        await self.process_action(table_id = table_id, player_idx = player_idx, action = "check")
                    else:
                        await self.process_action(table_id = table_id, player_idx = player_idx, action = "fold")
                    break

                
        #* когда игрок успевает походить сам, 
        #* process_action вызывает task.cancel(). 
        #* Внутри await asyncio.sleep(1) в этот момент 
        #* выбрасывается исключение CancelledError. 
        #* Блок except перехватывает его, 
        #* чтобы задача завершилась штатно и без ошибок в 
        #* консоли.
        except asyncio.CancelledError:
            print("Таймер остановлен: игрок сделал ход")   





        
            
    