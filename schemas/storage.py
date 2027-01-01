from typing import Literal
from pydantic import BaseModel

from core.models import Card, Deck, Player
from core.table import PokerTable

class CardSchema(BaseModel):
    rank: int
    suit: str

    @classmethod 
    def from_domain(cls, obj):
        
        return cls(rank = obj.rank, suit = obj.suit)
        

    def to_domain(self):
        return Card(rank=self.rank, suit=self.suit)

   
class DeckSchema(BaseModel):
    cards: list[CardSchema]

    @classmethod 
    def from_domain(cls, obj):
        

        return cls(cards = [CardSchema.from_domain(c) for c in obj.cards])
            
    def to_domain(self):
        deck = Deck()
        deck.cards = [c.to_domain() for c in self.cards]
        return deck 

class PlayerSchema(BaseModel):
    name: str
    stack: int
    current_bet: int
    is_folded: bool
    is_all_in: bool
    hand: list[CardSchema]
    user_id: int | None = None

    @classmethod 
    def from_domain(cls, obj):
        
        name = obj.name
        stack = obj.stack
        current_bet = obj.current_bet
        is_folded = obj.is_folded
        is_all_in = obj.is_all_in
        hand = [CardSchema.from_domain(c) for c in obj.hand]
        user_id = obj.user_id
        return cls(name = name, stack = stack, 
                   current_bet = current_bet, 
                   is_folded = is_folded, 
                   is_all_in = is_all_in, 
                   hand = hand,
                   user_id = user_id)
        
            
    def to_domain(self):

        player = Player(name = self.name, 
                        stack = self.stack,
                        user_id = self.user_id, 
                        current_bet = self.current_bet, 
                        is_folded = self.is_folded, 
                        is_all_in = self.is_all_in,
                        )
        player.hand = [c.to_domain() for c in self.hand]
        return player

class TableSchema(BaseModel):
    players: list[PlayerSchema]
    deck: DeckSchema | None = None
    board: list[CardSchema]
    small_blind: int
    big_blind: int
    stage: Literal["WAITING", "PREFLOP", "FLOP", "TURN", "RIVER", "SHOWDOWN"]
    pot: int
    current_max_bet: int
    actions_in_round: int
    dealer_idx: int
    current_turn_idx: int
    winner_idx: int | None = None
    winning_hand_name: str | None = None
    current_timer: int
    max_timer: int
    rest_time: int

    @classmethod 
    def from_domain(cls, obj):
        players = [PlayerSchema.from_domain(p) for p in obj.players]
        board = [CardSchema.from_domain(c) for c in obj.board]

        if getattr(obj, "deck", None) is not None:
            deck = DeckSchema.from_domain(obj.deck)
        else:
            deck = None

        winner_idx = None
        if obj.player_winner is not None:
            winner_idx = obj.players.index(obj.player_winner)

        return cls(players = players, board = board, 
                   deck = deck, winner_idx = winner_idx,
                   small_blind = obj.small_blind,
                   big_blind = obj.big_blind,
                   stage = obj.stage, 
                   pot = obj.pot, 
                   current_max_bet = obj.current_max_bet,
                   actions_in_round = obj.actions_in_round,
                   dealer_idx = obj.dealer_idx,
                   current_turn_idx = obj.current_turn_idx,
                   winning_hand_name = obj.winning_hand_name,
                   current_timer = obj.current_timer,
                   max_timer = obj.max_timer,
                   rest_time = obj.rest_time
                   )

    def to_domain(self):
        table = PokerTable(players=[p.to_domain() for p in self.players])
        table.small_blind=self.small_blind 
        table.big_blind=self.big_blind
        table.stage = self.stage
        table.pot = self.pot
        table.current_max_bet = self.current_max_bet
        table.actions_in_round = self.actions_in_round
        table.dealer_idx = self.dealer_idx
        table.current_turn_idx = self.current_turn_idx
        table.winning_hand_name = self.winning_hand_name
        table.current_timer = self.current_timer
        table.max_timer = self.max_timer
        table.rest_time = self.rest_time

        table.board = [c.to_domain() for c in self.board]
        table.deck = self.deck.to_domain() if self.deck else None
        table.player_winner = table.players[self.winner_idx] if self.winner_idx is not None else None

        return table














        





    


