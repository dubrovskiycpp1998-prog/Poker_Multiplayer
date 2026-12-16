let ws = null;
let myPlayerIdx = null;

document.getElementById("connect-btn").addEventListener("click", () => 
    {
        
        const tableId = document.getElementById("table-id").value;
        myPlayerIdx = Number(document.getElementById("player-idx").value);

    
        if (ws)
            ws.close()

        ws = new WebSocket(`ws://${window.location.host}/ws/${tableId}/${myPlayerIdx}`);
        ws.onmessage = (event) => { 
            const msg = JSON.parse(event.data)
            if (msg.type === "error")
        {
            document.getElementById("error-box").textContent = msg.message;
        }
            
        if (msg.type === "state")
        {
            document.getElementById("error-box").textContent = "";
            renderState(msg.data)
        }

        if (msg.type === "timer")
        {
          document.getElementById("timer").textContent = msg.rest_time;  
        }

        };

        
        

        
    });

function renderState(state)
{
    document.getElementById("stage").textContent = `Стадия: ${state.stage} (${state.current_turn_idx === myPlayerIdx ? "Ваш ход" : "Ход соперника"})`;
    document.getElementById("pot").textContent = `Банк: ${state.pot} (Ставка: ${state.current_max_bet})`;
    document.getElementById("board").textContent = `Борд: ${state.board.join(" ") || "—"}`;
    document.getElementById("villain").textContent = `${state.villain.name} | Стек: ${state.villain.stack} | Карты: ${state.villain.hand.join(" ")}`;
    document.getElementById("hero").textContent = `${state.hero.name} | Стек: ${state.hero.stack} | Карты: ${state.hero.hand.join(" ")}`;
    document.getElementById("hand_name").textContent = state.hero.hand_name || "Префлоп (ожидание флопа)";
    document.getElementById("current_turn_idx").textContent = `Ход ${state.current_turn_idx}`;
    document.getElementById("dealer_idx").textContent = `Дилер (SB): Player ${state.dealer_idx} твой ход | Большой блайнд (BB): Player ${1 - state.dealer_idx}`;
    document.getElementById("to_call").textContent = `Нужно доставить: ${state.to_call}`;
    document.getElementById("winner").textContent = state.winner_name ? `Победитель: ${state.winner_name} (${state.winning_hand_name})` : "";
      
}

document.querySelectorAll("[data-action]").forEach((btn) => 
    {  
        btn.addEventListener("click", () => 
        {
        if (!ws) return;
        const amount = Number(document.getElementById("bet-amount").value);
        ws.send(JSON.stringify({ type: "action", action: btn.dataset.action, amount: amount }));  
         
            
        });
        
    })

document.getElementById("start-hand-btn").addEventListener("click", () => 
    { if (ws) ws.send(JSON.stringify({ type: "start_hand" })); 
    });


