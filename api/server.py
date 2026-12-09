from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles


from api.ws_manager import ConnectionManager
from services.room_service import RoomService 

app = FastAPI()

room_service = RoomService()
manager = ConnectionManager()

@app.websocket("/ws/{table_id}/{player_idx}")
async def get_websocket(websocket: WebSocket, table_id: str, player_idx: int):
    await manager.connect(table_id, player_idx, websocket)

    if player_idx not in manager.active_connections.get(table_id, {}):
        return
    
    room_service.create_table(table_id)
    if len(manager.active_connections.get(table_id, {})) == 2:
        room_service.start_hand(table_id)
    await manager.broadcast_state(table_id, room_service)

    try:
        while True:
            data = await websocket.receive_json()

            try:
                msg_type = data.get("type")
                if msg_type == "start_hand":
                    room_service.start_hand(table_id)
                elif msg_type == "action":
                    action = data.get("action")
                    amount = data.get("amount", 0)
                    room_service.process_action(table_id, player_idx, action, amount)
                else:
                    raise ValueError("Неизвестный тип комманды")
                
                await manager.broadcast_state(table_id, room_service) 

            except Exception as e:
                await manager.send_error(table_id, player_idx, str(e))

    except WebSocketDisconnect:
        manager.disconnect(table_id, player_idx)


@app.get("/")
def read_root():    
    return FileResponse("static/index.html")

app.mount("/static", StaticFiles(directory="static"), name="static")

    
