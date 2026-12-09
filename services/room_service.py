from core.table import PokerTable
from core.models import Player 


class RoomService:
    def __init__(self):
        self.tables: dict[str, PokerTable] = {}

    def _get_table(self, table_id:str) -> PokerTable:
     
        table = self.tables.get(table_id)
        if table is None:
           raise ValueError(f"Стол {table_id} не найден")
        return table

    def create_table(self,table_id: str) -> PokerTable:
       
        if not table_id in self.tables:
            table = PokerTable([(Player("Player 0", 2000)), (Player("Player 1", 2000))])
            self.tables[table_id] = table
        return self.tables[table_id]


    def process_action(self, table_id: str, player_idx: int, action: str, amount: int = 0) -> None:
        table = self._get_table(table_id)

        if table.stage == "SHOWDOWN":
            raise ValueError("Раздача уже завершена")

        if table.current_turn_idx != player_idx:
            raise ValueError("Сейчас не ваш ход")
        
        table.handle_action(action=action, amount=amount)

    def start_hand(self, table_id: str):
        table = self._get_table(table_id)
        table.start_hand()

    def get_player_state(self, table_id: str, player_idx: int) -> dict:
        table = self._get_table(table_id)
        return table.get_state_for_player(player_idx)

    