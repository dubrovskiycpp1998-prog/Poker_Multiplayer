from core.table import PokerTable
from core.models import Player, Card
import pytest


@pytest.fixture
def table():
    poker_table = PokerTable([Player("Hero", 2000), Player("Villain", 2000)])
    poker_table.dealer_idx = 0
    poker_table.start_hand()

    return poker_table

def test_start_hand(table):

    assert table.current_turn_idx == table.dealer_idx
    table.handle_action(action = "call")
    assert len(table.players[1].hand) == 2
    assert len(table.players[0].hand) == 2
    assert table.pot == 40
    assert table.players[table.dealer_idx].stack == 1980
    assert table.players[table.current_turn_idx].stack == 1980
    assert table.stage == "PREFLOP"

    
def test_invalid_check(table):
    with pytest.raises(ValueError):
        table.handle_action("check")
    assert table.current_turn_idx == 0
    assert table.actions_in_round == 0

def test_fold_preflop(table):
    table.handle_action(action = "fold")
    
    assert table.pot == 0
    assert table.players[0].stack == 1990
    assert table.players[1].stack == 2010
    assert table.dealer_idx == 1 

def test_streets_progression(table):
    table.handle_action(action = "call")
    table.handle_action(action = "check")
    
    assert table.stage == "FLOP"
    assert len(table.board) == 3
    table.handle_action(action = "check")
    table.handle_action(action = "check")
   
    assert table.stage == "TURN"
    assert len(table.board) == 4
    table.handle_action(action = "check")
    table.handle_action(action = "check")
   
    assert table.stage == "RIVER"
    assert len(table.board) == 5

    table.handle_action(action = "check")
    table.handle_action(action = "check")
    assert table.stage == "SHOWDOWN"

def test_showdown_and_split_pot(table):
    
    table.handle_action(action = "call")
    table.handle_action(action = "check")
    
    assert table.stage == "FLOP"
    table.handle_action(action = "check")
    table.handle_action(action = "check")
    
    assert table.stage == "TURN"
    table.handle_action(action = "check")
    table.handle_action(action = "check")

    assert table.stage == "RIVER"
    table.handle_action(action = "check")
    table.board = [Card(10, "♠"),Card(11, "♠"), Card(12, "♠"), Card(13, "♠"), Card(14, "♠")]
    table.players[0].hand = [Card(2, "♥"), Card(3, "♥")]
    table.players[1].hand = [Card(4, "♦"), Card(5, "♦")]
    table.handle_action(action = "check")

    assert table.stage == "SHOWDOWN"
    
    
    table.resolve_winner()
    assert table.players[0].stack == 2000
    assert table.players[1].stack == 2000



