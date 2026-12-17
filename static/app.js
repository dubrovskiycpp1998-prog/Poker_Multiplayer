/**
 *  это клиентский контроллер: он управляет WebSocket-соединением 
 * в браузере, отправляет команды игрока на сервер 
 * при нажатии кнопок и перерисовывает DOM-элементы в index.html, 
 * когда от бэкенда приходят свежие данные.
 */

// Переменная, которая хранит активный объект WebSocket
let ws = null;

// запоминает, за каким местом (0 или 1) сидит текущий пользователь, 
// чтобы в renderState сравнивать state.current_turn_idx === myPlayerIdx 
// и писать «Ваш ход» или «Ход соперника». 
let myPlayerIdx = null;

document.getElementById("connect-btn").addEventListener("click", () => 
    {
        /**
         * Чтение параметров: забирает tableId из инпута и 
         * приводит значение <select> к числу (Number(...)), 
         * так как из HTML всегда приходят строки ("0" -> 0).
         */
        const tableId = document.getElementById("table-id").value;
        myPlayerIdx = Number(document.getElementById("player-idx").value);

        /**
         * Защита от висящих соединений: if (ws) ws.close() — 
         * если игрок нажал «Подключиться» повторно 
         * (например, решил сменить комнату), 
         * старый сокет принудительно закрывается 
         * перед открытием нового.
         */
        if (ws)
            ws.close()
        
        /**
         * Динамический адрес: ws://${window.location.host}/ws/... — 
         * window.location.host автоматически подставляет 
         * текущий адрес и порт сервера (например, 127.0.0.1:8000), 
         * поэтому адрес не придется переписывать при переезде 
         * на другой порт или домен
         */
        ws = new WebSocket(`ws://${window.location.host}/ws/${tableId}/${myPlayerIdx}`);
        /**
         * Маршрутизатор входящих сообщений (ws.onmessage): 
         * срабатывает каждый раз, когда ConnectionManager 
         * делает send_json. Парсит строку в объект 
         * (JSON.parse(event.data)) и смотрит на поле msg.type:
         */
        ws.onmessage = (event) => { 
            const msg = JSON.parse(event.data)
        // "error" — выводит текст ошибки в красный параграф #error-box.
            if (msg.type === "error")
        {
            document.getElementById("error-box").textContent = msg.message;
        }
        // "state" — очищает старую ошибку (textContent = "") 
        // и вызывает renderState(msg.data) для обновления всего стола   
        if (msg.type === "state")
        {
            document.getElementById("error-box").textContent = "";
            renderState(msg.data)
        }
        // "timer" — точечно обновляет только счетчик секунд #timer, 
        // не перерисовывая остальной стол.
        if (msg.type === "timer")
        {
          document.getElementById("timer").textContent = msg.rest_time;  
        }

        };  
    });

function renderState(state)
{
    if (state.stage === "WAITING")
    {
        document.getElementById("stage").textContent = `Ожидание второго игрока`
        document.getElementById("controls").style.display = "none"
        return 
    }
    document.querySelectorAll("[data-action]").forEach((btn) => 
    {
        btn.disabled = (state.current_turn_idx !== myPlayerIdx || state.stage === "SHOWDOWN")
    })
    
    document.getElementById("controls").style.display = "block"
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


