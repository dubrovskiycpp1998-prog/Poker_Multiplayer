from fastapi import WebSocket

from services.room_service import RoomService

class ConnectionManager:
    """
        Des: Отвечает за сетевой слой (WebSockets): 
        он хранит живые соединения игроков по столам, 
        управляет их подключением/отключением и рассылает 
        JSON-сообщения. Он ничего не знает о правилах покера — 
        это чистый «почтальон»
    
    """
    def __init__(self):
        """
            Здесь используется вложенный словарь 
            self.active_connections: dict[str, dict[int, WebSocket]]:
            Внешний ключ (str) — table_id (ID стола).
            Внутренний ключ (int) — player_idx (0 или 1, место игрока)
            Значение (WebSocket) — конкретный открытый сокет конкретного игрока.

            Такая структура позволяет быстро найти либо всех 
            игроков за столом (для рассылки), 
            либо одного конкретного игрока 
            (чтобы отправить ему личную ошибку или его 
            приватные карты).
        """
        self.active_connections: dict[str, dict[int, WebSocket]] = {}
        

    async def connect(self, table_id: str, player_idx: int,  
                      websocket: WebSocket):
        """
          Входной контроль и рукопожатие

        Args:
            table_id (str): Конкретный стол
            player_idx (int): Конкретный игрок
            websocket (WebSocket): конкретный открытый сокет конкретного игрока
        """
        #* Код 1008 в протоколе WebSocket означает 
        #* Policy Violation (нарушение правил)
        if player_idx not in (0, 1): 
            await websocket.close(code=1008) 
            return
        #* Защита от дублей, не дает двум вкладкам 
        # браузера зайти под одним игроком.  
        if table_id not in self.active_connections:
            self.active_connections[table_id] = {}
        if player_idx in self.active_connections[table_id]:
            await websocket.accept()
            await websocket.close(code=1008)
            return
        
        #* Регистрация: await websocket.accept() завершает 
        #* WebSocket-рукопожатие, после чего сокет сохраняется в словарь.
        await websocket.accept()
        self.active_connections[table_id][player_idx] = websocket

    def disconnect(self, table_id: str, player_idx: int):
        """
        Чистит словарь в памяти

        Args:
            table_id (str): Конкретный стол
            player_idx (int): Конкретный игрок
        """
        
        if table_id in self.active_connections:
            #*  безопасно удаляет игрока из стола 
                #* (второй аргумент None нужен, чтобы не упасть с KeyError
            self.active_connections[table_id].pop(player_idx, None)

            #* если за столом не осталось ни одного 
                #* подключенного игрока, удаляется и сам ключ стола
            if not self.active_connections[table_id]:
                self.active_connections.pop(table_id, None)

    async def broadcast_state(self, table_id: str, room_service: RoomService):
        """
        Рассылка данных

        Args:
            table_id (str): Конкретный стол
            room_service (RoomService): Объект room_service

            Единый формат протокола: все сообщения уходят в 
            виде словаря с ключом "type" 
            ("state", "timer", "error"), 
            чтобы фронтенд в ws.onmessage легко понимал, 
            что именно пришло
        """
        #*Персональный стейт: в цикле для каждого player_idx 
        #*вызывается room_service.get_player_state(table_id, player_idx). 
        #*То есть игроку 0 отправляется JSON, 
        #*где скрыты карты игрока 1, и наоборот. 
        #* Мы не шлем один общий JSON всем.

        #*list(self.active_connections.get(table_id, {}).items()) 
        #* создает копию списка пар (игрок, сокет) перед началом цикла. 
        #* Это нужно из-за блока except: если при отправке случится обрыв 
        #* связи, вызовется self.disconnect(), который изменит словарь. 
        #* В Python изменение словаря прямо во время итерации по нему 
        #* вызывает RuntimeError: dictionary changed size during iteration — 
        #* list()
        for player_idx, ws in list(self.active_connections.get(table_id, {}).items()):
            state = await room_service.get_player_state(table_id, player_idx)
            try:
                await ws.send_json({"type": "state", "data": state})
            except Exception:
                self.disconnect(table_id, player_idx)

    async def send_error(self, table_id: str, player_idx: int, message: str):
        """
        Адресное сообщение.
        Отправляет сообщение только одному игроку 
        (например, когда он нажал «Чек», но в него уже поставили 
        ставку, и RoomService выбросил ValueError

        Args:
            table_id (str): Конкретный стол
            player_idx (int): Конкретный игрок
            message (str): Сообщение игроку об ошибке
        """
        ws = self.active_connections.get(table_id, {}).get(player_idx)
        if ws:
            await ws.send_json({"type": "error", "message": message}) 


    async def broadcast_timer(self, table_id: str, rest_time: int):
        """
        Рассылка сообщений таймера

        Args:
            table_id (str): Конкретный стол
            rest_time (int): Таймер, сколько осталось времени
            
        """
        #! Копия списка защищает от RuntimeError при 
        #! разрыве соединения в цикле
        for player_idx, ws in list(self.active_connections.get(table_id, {}).items()):
            try:
                await ws.send_json({"type": "timer", "rest_time": rest_time})
            except Exception:
                self.disconnect(table_id, player_idx)
        
    
        
    