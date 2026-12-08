from core.table import PokerTable
from core.models import Player
import os

class Main_Game_Loop:
    def __init__(self):
        self.poker_table = PokerTable([Player("Hero", 2000), Player("Villain", 2000)])
    def render_table(self, state: dict):
        #os.system('cls' if os.name == 'nt' else 'clear')
        state = self.poker_table.get_state_for_player(self.poker_table.current_turn_idx)
        print("-|------------------------------------------------------------------------------------------------|")
        print(f"|-{state["villain"]["hand"]}--{state["villain"]["current_bet"]}--{state["villain"]["hand"]}------|")
        print("-|------------------------------------------------------------------------------------------------|")
        print(f"|-------------------------{f"Текущий размер банка: {state['pot']}"}------------------------------|")
        print(f"|------------{f"Борд: {state["board"]}"}---------------------------------------------------------|")
        print("-|------------------------------------------------------------------------------------------------|")
        print(f"|-{state["hero"]["hand"]}--{state["hero"]["current_bet"]}--{state["hero"]["hand_name"]}----------|")
        print("-|------------------------------------------------------------------------------------------------|")

    def render_showdown(self, state: dict):
        state = self.poker_table.get_state_for_player(self.poker_table.current_turn_idx)
        self.poker_table.resolve_winner()
        state = self.poker_table.get_state_for_player(self.poker_table.current_turn_idx)
        if state['winning_hand_name'] == None:
            print(f"Победитель: {state['winner_name']} (оппонент сбросил карты)")
        print(f"Победитель: {state['winner_name']}, выигравшая комбинация: {state['winning_hand_name']}")
        input("Нажмите Enter, чтобы начать следующую раздачу...")

    def Game_Loop(self):
        while self.poker_table.players[0].stack > 0 and self.poker_table.players[1].stack > 0:

            self.poker_table.start_hand()

            while self.poker_table.stage != "SHOWDOWN":
                state = self.poker_table.get_state_for_player(self.poker_table.current_turn_idx)
                self.render_table(state = state)
                
                to_call = state["current_max_bet"] - state["hero"]["current_bet"]
                if to_call > 0:
                    print(f"Текущий игрок: {state['hero']['name']}, нужно доставить: {to_call}")
                elif to_call == 0:
                    print(f"Текущий игрок: {state['hero']['name']}, можно чекнуть или рейзнуть")

                user_action = input("Введите действие (fold / check / call / raise): ").strip().lower()
                raise_amount = 0
                if user_action == "raise":
                    try:
                        raise_amount = int(input("Введите общую сумму ставки: "))
                    except ValueError:
                        print("Нужно ввести целое число")
                        continue

                elif user_action =="check" and state["current_max_bet"] != state["hero"]["current_bet"]:
                    print (f"Нельзя чекнуть, нужно доставить {to_call}")
                    continue
                self.poker_table.handle_action(user_action, raise_amount)
                
                
                if self.poker_table.stage == "SHOWDOWN":
                    state = self.poker_table.get_state_for_player(self.poker_table.current_turn_idx)
                    self.render_showdown(state = state) 

if __name__ == "__main__":
    
    game_loop = Main_Game_Loop()
    game_loop.Game_Loop()
    #poker_table.start_hand()
     
    

    #print(state["stage"])
                        #print(state["villain"]["hand"])
                        #print(state["hero"]["hand"])
                        #current_player = self.poker_table.players[self.poker_table.current_turn_idx]
    
                        #print(state["hero"]["hand_name"])
                        #print(state["hero"]["stack"])
                        #print(state["villain"]["stack"])
                        
                        #print(state["board"])
                        #print(f"Текущий пот: {state['pot']}")
                        #print(state["hero"]["name"])
                        #print(state["villain"]["name"])
                        #print(state["hero"]["current_bet"])
                        #print(state["villain"]["current_bet"])
                        #print(f" Сколько нужно доставить : {state['current_max_bet'] - state['hero']['current_bet']}")               
                        #print(f"Текущий игрок: {current_player.name}")
                        #print(f"Текущий ход: {state['current_turn_idx']}")