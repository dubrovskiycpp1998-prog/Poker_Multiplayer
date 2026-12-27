
import random

from core.evaluator import  HandEvaluator
from core.models import Deck

"""
    Создает игровой стол и отвечает за внутреннюю игровую логику

"""
class PokerTable:
    """
        Содержит:
        
    """
    def __init__(self, players, player_winner = None, 
                 small_blind=10, 
                 big_blind=20):
        self.players = players
        self.evaluator = HandEvaluator()

        
        self.small_blind = small_blind
        self.big_blind = big_blind
        self.stage = "WAITING"
        self.player_winner = player_winner


        self.board = []
        self.pot = 0
        self.current_max_bet = 0
        self.dealer_idx = random.randint(0, 1)
        self.current_turn_idx = 0
        self.actions_in_round = 0
        #self.who_is_dealer = 0
        #self.who_is_dealer = random.randint(1, 20)
        self.player_winner = None
        self.winning_hand_name = None

        #* Переменные для таймера
        self.current_timer = 0
        self.max_timer = 15
        self.rest_time = self.max_timer - self.current_timer

###############################################################################        
    #* 1. def start_hand для раздачи карт и определения позиции
            #* SB, BB, dealer
    def start_hand(self):
        self.deck = Deck()
        self.deck.shuffle()
        self.board = []
        self.pot = 0
        self.actions_in_round = 0
        self.stage = "PREFLOP"
        self.player_winner = None
        self.winning_hand_name = None

        for player in self.players:
            player.hand = self.deck.deal(2)
            player.current_bet = 0
            player.is_folded = False
            player.is_all_in = False

        ##################################################
        #* Определение первого хода и ставок блайндов в 
        #*      зависимости от того, кто является дилером
        ##################################################

        sb_idx = self.dealer_idx
        bb_idx = (self.dealer_idx + 1) % 2
        
        self.pot += self.players[sb_idx].bet(self.small_blind)
        self.pot += self.players[bb_idx].bet(self.big_blind)

        self.current_max_bet = self.big_blind
        self.current_turn_idx = self.dealer_idx

####################################################################################       
    #*Функция отвечает за действия по улицам check, raise, fold, call
    def handle_action(self, action, amount = 0):
        player = self.players[self.current_turn_idx]
        self.action = action


        if action == "fold":
            self.stage = "SHOWDOWN"
            player.is_folded = True
            self.resolve_winner()
            return
            

        elif action == "check":
            if player.current_bet != self.current_max_bet:
                raise ValueError("Ошибка, Чек невозможен")
             
        elif action == "call":
            if player.current_bet >= self.current_max_bet:
                raise ValueError("Ошибка")
        
            to_call = self.current_max_bet - player.current_bet
            self.pot += player.bet(to_call)
            
        #TODO В дальнейшем добавить ветвление условия, предлагать игроку
        #TODO bet или Raise
        elif action == "raise":
            if amount <= self.current_max_bet:
                raise ValueError("Рейз должен быть выше текущей ставки")
    
            to_call = amount - player.current_bet
            self.pot += player.bet(to_call)
            self.current_max_bet = player.current_bet

        #! Переменнная actions_in_round отвечает за то, что все игроки сходили,
        #! Считает ходы     
        self.actions_in_round += 1
        self.current_turn_idx = (self.current_turn_idx + 1) % 2

        #! Проверка, если сходили оба игрока и ставки уравнены 
        if self.actions_in_round >= 2 and self.players[0].current_bet == self.players[1].current_bet:
            #! Ситавция, когда один из игроков в олл ине
            if self.players[0].current_bet == self.players[1].current_bet and self.players[self.current_turn_idx].stack == 0:
                cards_needed = 5 - len(self.board)
                self.board.extend(self.deck.deal(cards_needed))
                self.stage = "SHOWDOWN"
                self.resolve_winner()
            #* Переключение на следующую улицу торгов    
            else:
                self.next_stage()


    """
    #* Переключение на след улицу торгов и выдача след карт борда
    """    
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
            self.resolve_winner()

    #* Функция определения победителя
    def resolve_winner(self):

        self.dealer_idx = (self.dealer_idx + 1) % 2

        """
            #* Если один из игроков сфолдил
        """
        if self.players[0].is_folded:
            self.players[1].stack += self.pot
            self.player_winner = self.players[1]
            self.pot = 0
            return
        elif self.players[1].is_folded:
            self.players[0].stack += self.pot
            self.player_winner = self.players[0]
            self.pot = 0
            return

        """
            #* Определение выиграшной комбинации
        
        """
        score_0, hand_name_0 = self.evaluator.evaluate_combination(self.board, self.players[0].hand)
        score_1, hand_name_1 = self.evaluator.evaluate_combination(self.board, self.players[1].hand)
        
        """
            #* Чем меньше очков, тем лучше комбинация 
        
        """
        if score_0 < score_1:
            print ("Победил первый игрок")
            self.player_winner = self.players[0]
            self.players[0].stack += self.pot
            self.winning_hand_name = hand_name_0
        elif score_1 < score_0:
            print ("Победил второй игрок")
            self.player_winner = self.players[1]
            self.players[1].stack += self.pot
            self.winning_hand_name = hand_name_1

        #TODO Дописать условие, что если банк нечетный
        elif score_0 == score_1:
            
            print("Ничья")
            #* Сплит, банк четный / нечетный
            if self.pot % 2 == 0:
            
                self.players[0].stack += self.pot // 2
                self.players[1].stack += self.pot // 2
            else:
                self.players[self.big_blind].stack += self.pot // 2
                self.players[self.small_blind].stack += self.pot // 2 + 1

        #* Обнуление пота, на след раздачу
        self.pot = 0



    def get_state_for_player(self, player_idx: int):
        """
            Функция нужна для отображения информация в консоли и вебе

        Args:
            player_idx (int): _description_

        Raises:
            ValueError: _description_

        Returns:
            _type_: _description_
        """
        if player_idx in (0, 1):
            hero = self.players[player_idx]
            villain = self.players[1 - player_idx]
        else:
            raise ValueError("Неверный индекс игрока")

        #* Подпись комбинации игрока
        if len(self.board) >= 3 and hero.hand:
            _,hero_hand_name = self.evaluator.evaluate_combination(self.board, hero.hand)
        else:
            hero_hand_name = None

        #* Показывает, сколько нужно доставить
        self.to_call = self.current_max_bet - hero.current_bet

        #* Возвращаемые значения, нужны для отображение в HTML и JS
        return {
            "hero": {"name": hero.name, "stack": hero.stack, "hand": [str(c) for c in hero.hand], "hand_name": hero_hand_name, "current_bet": hero.current_bet},
            "villain": {"name": villain.name, "stack": villain.stack, "is_folded": villain.is_folded,"current_bet": villain.current_bet, "hand": [str(c) for c in villain.hand] if self.stage == "SHOWDOWN" and not villain.is_folded else ["?", "?"]},
            "board": [str(c) for c in self.board],
            "pot": self.pot,
            "current_max_bet": self.current_max_bet,
            "stage": self.stage,
            "current_turn_idx": self.current_turn_idx,
            "dealer_idx": self.dealer_idx,
            "to_call": self.to_call,
            #"timer": self.rest_time,
            "winner_name": self.player_winner.name if self.player_winner else None, 
            "winning_hand_name": self.winning_hand_name
        }