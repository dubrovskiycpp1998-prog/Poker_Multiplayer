from fastapi import WebSocket
from services.room_service import RoomService

class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[str, dict[int, WebSocket]] = {}

    async def connect(self, table_id: str, player_idx: int,  websocket: WebSocket):
        if player_idx not in (0, 1): 
            await websocket.close(code=1008) 
            return
          
        if table_id not in self.active_connections:
            self.active_connections[table_id] = {}
        if player_idx in self.active_connections[table_id]:
            await websocket.accept()
            await websocket.close(code=1008)
            return

        await websocket.accept()
        self.active_connections[table_id][player_idx] = websocket

    def disconnect(self, table_id: str, player_idx: int):
        
        if table_id in self.active_connections:
            self.active_connections[table_id].pop(player_idx, None)
            if not self.active_connections[table_id]:
                self.active_connections.pop(table_id, None)

    async def broadcast_state(self, table_id: str, room_service: RoomService):
        for player_idx, ws in list(self.active_connections.get(table_id, {}).items()):
            state = room_service.get_player_state(table_id, player_idx)
            try:
                await ws.send_json({"type": "state", "data": state})
            except Exception:
                self.disconnect(table_id, player_idx)

    async def send_error(self, table_id: str, player_idx: int, message: str):
        ws = self.active_connections.get(table_id, {}).get(player_idx)
        if ws:
            await ws.send_json({"type": "error", "message": message}) 
