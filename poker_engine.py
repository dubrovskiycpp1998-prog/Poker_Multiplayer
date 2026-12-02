import random
from treys import Evaluator, Card as TreysCard 


class Evalute_combination:
    
    def Evalute_Combination(self, board, players):
        evaluator = Evaluator()
        board_treys = [c.to_treys_str() for c in board]
        hand_0 = [c.to_treys_str() for c in players[0].hand]
        hand_1 = [c.to_treys_str() for c in players[1].hand]

        score_0 = evaluator.evaluate(board_treys, hand_0)
        score_1 = evaluator.evaluate(board_treys, hand_1)
        
        hand_name_0 = evaluator.class_to_string(evaluator.get_rank_class(score_0))
        hand_name_1 = evaluator.class_to_string(evaluator.get_rank_class(score_1))
        
        return hand_0, hand_1, score_0, score_1, hand_name_0, hand_name_1
                


class Card:
    def __init__(self, rank, suit):
        self.rank = rank
        self.suit = suit
    RANKS = {
            2: "2",
            3: "3",
            4: "4",
            5: "5",
            6: "6",
            7: "7",
            8: "8",
            9: "9",
            10: "10",
            11: "J",
            12: "Q",
            13: "K",
            14: "A"
            }
    
    SUITS = ("♠", "♣", "♦", "♥")
    

    def __str__(self):
      
        return f"{self.RANKS[self.rank]}{self.suit}"

    def __repr__(self):
        return self.__str__()

    def to_treys_str(self):
        SUITS_TREYS = {
            "♠": "s", 
            "♣": "c", 
            "♦": "d", 
            "♥": "h"}
        RANK_TREYS = {
            "10": "T"}
        
        rank_str = self.RANKS[self.rank]
        if rank_str == "10":
            rank_str = "T"


        card_str: str
        card_str = rank_str + SUITS_TREYS[self.suit]
    
        return TreysCard.new(card_str)

       

class Deck:
    def __init__(self):
        self.cards = []
        for suit in Card.SUITS:
            for rank in Card.RANKS:
                self.cards.append(Card(rank, suit)) 

    def shuffle(self):
        random.shuffle(self.cards)
        
    def deal(self, count=1):
        delete_cards = []
        i = 0
        for i in range(count):
           delete_cards.append(self.cards.pop())

        return delete_cards
    

#deck = Deck()
#deck.shuffle()
#print (deck.deal(2))

class Player:
    def __init__(self, name, 
                 stack,
                 is_all_in = False,  
                 current_bet = 0, 
                 is_folded = False,
                 ):
        self.name = name
        self.stack = stack
        self.current_bet = current_bet
        self.is_folded = is_folded
        self.is_all_in = is_all_in

        self.hand = []

    def __str__(self):
        return self.name

    def bet(self, amount):
        actual_bet = min(amount, self.stack)
        self.stack -= actual_bet
        self.current_bet += actual_bet

        return actual_bet

class PokerTable:
    def __init__(self, players, player_winner = None, 
                 small_blind=10, 
                 big_blind=20):
        self.players = players

        
        self.small_blind = small_blind
        self.big_blind = big_blind
        self.stage = "PREFLOP"
        self.player_winner = player_winner


        self.board = []
        self.pot = 0
        self.current_max_bet = 0
        self.dealer_idx = 0
        self.current_turn_idx = 0
        self.actions_in_round = 0

    def start_hand(self):
        self.deck = Deck()
        self.deck.shuffle()
        self.board = []
        self.pot = 0
        self.actions_in_round = 0
        self.stage = "PREFLOP"

        for player in self.players:
            player.hand = self.deck.deal(2)
            player.current_bet = 0
            player.is_folded = False
            player.is_all_in = False

        sb_idx = self.dealer_idx
        bb_idx = (self.dealer_idx + 1) % 2

        self.pot += self.players[sb_idx].bet(self.small_blind)
        self.pot += self.players[bb_idx].bet(self.big_blind)

        self.current_max_bet = self.big_blind
        self.current_turn_idx = self.dealer_idx

    def handle_action(self, action, amount=0):
        player = self.players[self.current_turn_idx]
        self.action = action

        if action == "fold":
            self.stage = "SHOWDOWN"
            player.is_folded = True
            return
            

        elif action == "check":
            if player.current_bet != self.current_max_bet:
                print("Чек невозможен")
                return
            

        elif action == "call":
            if player.current_bet >= self.current_max_bet:
                print("Ошибка")
                return
            to_call = self.current_max_bet - player.current_bet
            self.pot += player.bet(to_call)
            

        elif action == "raise":
            if amount <= self.current_max_bet:
                print("Рейз должен быть выше текущей ставки")
                return
            to_call = amount - player.current_bet
            self.pot += player.bet(to_call)
            self.current_max_bet = player.current_bet
            
        self.actions_in_round += 1
        self.current_turn_idx = (self.current_turn_idx + 1) % 2

        if self.actions_in_round >= 2 and self.players[0].current_bet == self.players[1].current_bet:
            if self.players[0].current_bet == self.players[1].current_bet and self.players[self.current_turn_idx].stack == 0:
                cards_needed = 5 - len(self.board)
                self.board.extend(self.deck.deal(cards_needed))
                self.stage = "SHOWDOWN"
            self.next_stage()
         


    def next_stage(self):
        for player in self.players:
            player.current_bet = 0
        self.current_max_bet = 0
        self.actions_in_round = 0
        self.current_turn_idx = (self.dealer_idx + 1) % 2

        if self.stage == "PREFLOP":
            self.board.extend(self.deck.deal(3))
            #print(f" ({self.players[self.current_turn_idx].hand}): {self.hand_name_0}")
            self.stage = "FLOP"
        elif self.stage == "FLOP":   
            self.board.extend(self.deck.deal(1))
            self.stage = "TURN"
        elif self.stage == "TURN":
            self.board.extend(self.deck.deal(1))
            self.stage = "RIVER"
        elif self.stage == "RIVER":    
            self.stage = "SHOWDOWN"

    def resolve_winner(self):

        self.dealer_idx = (self.dealer_idx + 1) % 2
       
        if self.players[0].is_folded:
            self.players[1].stack += self.pot
            self.pot = 0
            return
        elif self.players[1].is_folded:
            self.players[0].stack += self.pot
            self.pot = 0
            return

        evalute_combination = Evalute_combination()
        hand_0, hand_1, score_0, score_1, hand_name_0, hand_name_1 = evalute_combination.Evalute_Combination(self.board, self.players)
        
        if score_0 < score_1:
            print ("Победил первый игрок")
            self.player_winner = self.players[0]
            self.players[0].stack += self.pot
        elif score_1 < score_0:
            print ("Победил второй игрок")
            self.player_winner = self.players[1]
            self.players[1].stack += self.pot
        elif score_0 == score_1:
            print("Ничья")
            
            self.players[0].stack += self.pot // 2
            self.players[1].stack += self.pot // 2

            self.pot = 0