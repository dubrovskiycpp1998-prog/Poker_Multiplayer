from treys import Evaluator, Card as TreysCard 

class HandEvaluator:
    def __init__(self):
        self.evaluator = Evaluator()
    
    #def evaluate_combination(self, board, players):
        
        #board_treys = [c.to_treys_str() for c in board]
        #hand_0 = [c.to_treys_str() for c in players[0].hand]
        #hand_1 = [c.to_treys_str() for c in players[1].hand]

        #score_0 = self.evaluator.evaluate(board_treys, hand_0)
        #score_1 = self.evaluator.evaluate(board_treys, hand_1)
        
        #hand_name_0 = self.evaluator.class_to_string(self.evaluator.get_rank_class(score_0))
        #hand_name_1 = self.evaluator.class_to_string(self.evaluator.get_rank_class(score_1))
        
        #return hand_0, hand_1, score_0, score_1, hand_name_0, hand_name_1
                

    def evaluate_combination(self, board, hand):
        
        board_treys = [c.to_treys_str() for c in board]
        hand_treys = [c.to_treys_str() for c in hand]
       

        score = self.evaluator.evaluate(board_treys, hand_treys)
        
        
        hand_name = self.evaluator.class_to_string(self.evaluator.get_rank_class(score))
        
        return score, hand_name
                