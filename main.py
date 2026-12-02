from poker_engine import PokerTable, Player, Evalute_combination

class Main_Game_Loop:
       
    def Game_Loop(board, players):
        while poker_table.players[0].stack > 0 and poker_table.players[1].stack > 0:

            poker_table.start_hand()

            while poker_table.stage != "SHOWDOWN":
                current_player = poker_table.players[poker_table.current_turn_idx]
                print(current_player.hand)
                print(current_player.stack)
                
                print(poker_table.stage)
                print(poker_table.board)
                print(f"Текущий пот: {poker_table.pot}")
                print(poker_table.players[poker_table.current_turn_idx].name)
                print(poker_table.players[poker_table.current_turn_idx].hand)
                print(f" Сколько нужно доставить : {poker_table.current_max_bet - current_player.current_bet}")
                    

                user_action = input("Введите действие (fold / check / call / raise): ").strip().lower()
                raise_amount = 0
                if user_action == "raise":
                    try:
                        raise_amount = int(input("Введите общую сумму ставки: "))
                    except ValueError:
                        print("Нужно ввести целое число")
                        continue


                poker_table.handle_action(user_action, raise_amount)

            poker_table.resolve_winner()
            evalute_combination = Evalute_combination()
            hand_0, hand_1, score_0, score_1, hand_name_0, hand_name_1 = (
            evalute_combination.Evalute_Combination(
            poker_table.board, poker_table.players
                                                    )
                                                                            )
            print(f"{poker_table.player_winner.name} ({poker_table.player_winner.hand}): {hand_name_0}")
            

if __name__ == "__main__":
    poker_table = PokerTable([Player("Hero", 2000), Player("Villain", 2000)])
    game_loop = Main_Game_Loop()
    game_loop.Game_Loop(players = "Hero")
    #poker_table.start_hand()
     
    