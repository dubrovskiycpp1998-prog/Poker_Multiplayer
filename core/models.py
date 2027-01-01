import random
from treys import Card as TreysCard 

"""Создаем класс карты, колоду и игрока

"""
#############################################################################    
class Card:
    def __init__(self, rank, suit):
        self.rank = rank
        self.suit = suit

        """
            Создаем словарь из карт от 2 до А,
            А также лист мастей
        """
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
        """
        #* Перевод мастей для библиотеки treys

        """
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

#############################################################################           
"""
    #* Генерируем колоду из 52 карт
"""
class Deck:
    def __init__(self):
    #* создаем пустой список
        self.cards = []
        #* Циклом проходимся: Берем масть и для нее берем номинал
        #* Записываем в список self.cards каждую руку
        for suit in Card.SUITS:
            for rank in Card.RANKS:
                self.cards.append(Card(rank, suit)) 

#############################################################################    
    #* Перемешиваем колоду
    def shuffle(self):
        random.shuffle(self.cards)
#############################################################################    
    #* Раздача карт    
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
                 user_id: int | None = None,
                 is_all_in = False,  
                 current_bet = 0, 
                 is_folded = False,
                 ):
        self.name = name
        self.stack = stack
        self.user_id = user_id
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