from core.table import PokerTable
from core.models import Player 


class RoomService:
    def __init__(self):
        self.tables: dict[str, PokerTable] = {}
      

    def create_table(self, new_table: str) -> PokerTable:

        if not new_table in self.tables:
            table_id = PokerTable([(Player("Player 0", 2000)), (Player("Player 1", 2000))])
            self.tables[table_id] = new_table
        return self.tables[new_table]


    def process_action(self, table_id_name: str, player_idx: int, action: str, amount: int = 0) -> PokerTable:
        table = self.tables.get(table_id_name)

        if table.stage != "SHOWDOWN" and table.current_turn_idx == player_idx:
            table.handle_action(action = action, amount = amount)

        elif table.current_turn_idx != player_idx:
            raise ValueError("Сейчас не ваш ход")

    def start_hand(self, table_id: str):
        table = self.tables.get(table_id)
        table.start_hand()

    def get_player_state(self, table_id: str, player_idx: int) -> dict:
        table = self.tables.get(table_id)
        return table.get_state_for_player(player_idx)

    