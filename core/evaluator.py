from treys import Evaluator, Card as TreysCard 

"""_summary_

Returns:
    _type_: Определение комбинации с помощью библиотеки treys
"""

class HandEvaluator:
    def __init__(self):

        """
          Создаем объект класса Evaluator
        """
        self.evaluator = Evaluator()
    
    def evaluate_combination(self, board, hand):
        """_summary_

        Args:
            board (_type_): Берем текущий борд
            hand (_type_): Берем текущую руку

        Returns:
            _type_: Возвращает весь score и название руки hand_name
        """
        #################################################################################
        #* Используем генераторы списков list comprehension
        #*1. for c in board — программа берет по очереди 
            #* каждую карту c из вашего списка board (карты на столе)
        #*2. c.to_treys_str() — у каждой карты вызывается метод, 
            #* который переводит её в строковый вид, 
            #* нужный библиотеке treys (например, 'As' для туза пик 
            #* или 'Td' для десятки бубен).
        #*3. [ ... ] — квадратные скобки собирают все полученные 
            #* строки в новый готовый список board_treys

        board_treys = [c.to_treys_str() for c in board]
        hand_treys = [c.to_treys_str() for c in hand]

       ##################################################################
        #* Функция определяет вес (силу комбинации)
        """ Метод evaluate() принимает карты стола и карты руки, 
                находит лучшую 5-карточную комбинацию и возвращает 
                её числовой ранг (score) от 1 до 7462.
            Чем меньше число score, тем сильнее комбинация

  
        """
        score = self.evaluator.evaluate(board_treys, hand_treys)

        ########################################################################
        #* Пишет название комбинации
        """
            self.evaluator.get_rank_class(score) 
            Он превращает точный ранг score (например, 1600) 
            в номер класса комбинации (от 1 до 9, где 1 — Стрит-флеш, 
            2 — Каре и т.д.)
            Внешний метод class_to_string() 
            переводит этот номер класса в читаемую 
            английскую строку: например, 'Full House', 
            'Flush' или 'Two Pair'
        """ 
        hand_name = self.evaluator.class_to_string(self.evaluator.get_rank_class(score))
        
        return score, hand_name
                