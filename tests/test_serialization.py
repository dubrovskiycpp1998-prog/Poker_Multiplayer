from core.table import PokerTable
from core.models import Player, Card
import pytest

from schemas.storage import TableSchema


@pytest.fixture
def table():
    poker_table = PokerTable([Player("Hero", 2000), Player("Villain", 2000)])
    return poker_table

def test_serialization_waiting(table):
    raw_json = TableSchema.from_domain(table).model_dump_json()
    restored_table = TableSchema.model_validate_json(raw_json).to_domain()

    assert restored_table.stage =="WAITING"
    assert restored_table.deck is None

def test_serialization_table(table):
    table.start_hand()
    table.handle_action(action = "raise", amount = 60)
    #*Перевод в JSON Сериализация
    raw_json = TableSchema.from_domain(table).model_dump_json()
    
    #* Перевод обратно
    restored_table = TableSchema.model_validate_json(raw_json).to_domain()

    assert restored_table.pot == table.pot
    assert restored_table.current_max_bet == table.current_max_bet
    assert restored_table.current_turn_idx == table.current_turn_idx
    assert len(restored_table.deck.cards) == len(table.deck.cards)
    restored_table.handle_action("call")
    assert len(restored_table.board) == 3
    assert [str(c) for c in restored_table.players[0].hand] == [str(c) for c in table.players[0].hand]
    
