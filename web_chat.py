import os
import sqlite3
from datetime import datetime
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)
DB_FILE = "chat.db"

def init_db():
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender TEXT NOT NULL,
                text TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

init_db()

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>Chillgram Web</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
        body { background: #0e1621; color: #fff; height: 100dvh; display: flex; flex-direction: column; }
        header { background: #17212b; padding: 14px 16px; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #0b121b; }
        header h1 { font-size: 18px; font-weight: 600; }
        #user-badge { font-size: 13px; color: #64b5f6; cursor: pointer; }
        #chat-box { flex: 1; overflow-y: auto; padding: 14px; display: flex; flex-direction: column; gap: 8px; }
        .msg { max-width: 78%; padding: 9px 13px; border-radius: 14px; background: #182533; align-self: flex-start; word-wrap: break-word; }
        .msg.me { background: #2b5278; align-self: flex-end; }
        .msg .sender { font-size: 12px; font-weight: 600; color: #64b5f6; margin-bottom: 3px; }
        .msg.me .sender { display: none; }
        .msg .meta { font-size: 10px; color: #8a9aa9; text-align: right; margin-top: 4px; }
        form { background: #17212b; padding: 10px; display: flex; gap: 8px; }
        input { flex: 1; background: #242f3d; border: none; border-radius: 20px; padding: 11px 16px; color: #fff; font-size: 15px; outline: none; }
        button { background: #5288c1; border: none; border-radius: 50%; width: 42px; height: 42px; color: #fff; font-size: 18px; cursor: pointer; display: flex; align-items: center; justify-content: center; }
        #login-modal { position: fixed; inset: 0; background: #0e1621; display: flex; align-items: center; justify-content: center; padding: 20px; z-index: 10; }
        .card { background: #17212b; padding: 24px; border-radius: 16px; width: 100%; max-width: 340px; text-align: center; }
        .card h2 { margin-bottom: 14px; font-size: 20px; }
        .card input { width: 100%; margin-bottom: 12px; border-radius: 10px; }
        .card button { width: 100%; border-radius: 10px; height: 44px; font-size: 15px; font-weight: 600; }
    </style>
</head>
<body>
    <div id="login-modal">
        <div class="card">
            <h2>Вход в Chillgram</h2>
            <input type="text" id="nick-input" placeholder="Введите ваш ник..." maxlength="25">
            <button onclick="saveNick()">Продолжить</button>
        </div>
    </div>

    <header>
        <h1>Chillgram</h1>
        <span id="user-badge" onclick="changeNick()"></span>
    </header>

    <div id="chat-box"></div>

    <form onsubmit="sendMsg(event)">
        <input type="text" id="msg-input" placeholder="Сообщение..." autocomplete="off">
        <button type="submit">➤</button>
    </form>

    <script>
        let nickname = localStorage.getItem("chillgram_nick") || "";
        let lastId = 0;

        function updateUI() {
            if (nickname) {
                document.getElementById("login-modal").style.display = "none";
                document.getElementById("user-badge").textContent = nickname + " (сменить)";
            } else {
                document.getElementById("login-modal").style.display = "flex";
            }
        }

        function saveNick() {
            const val = document.getElementById("nick-input").value.trim();
            if (!val) return;
            nickname = val;
            localStorage.setItem("chillgram_nick", nickname);
            updateUI();
        }

        function changeNick() {
            localStorage.removeItem("chillgram_nick");
            nickname = "";
            updateUI();
        }

        async function loadMessages() {
            try {
                const res = await fetch("/api/messages?after=" + lastId);
                const data = await res.json();
                const box = document.getElementById("chat-box");
                const wasAtBottom = box.scrollHeight - box.scrollTop <= box.clientHeight + 60;

                data.forEach(m => {
                    lastId = Math.max(lastId, m.id);
                    const div = document.createElement("div");
                    div.className = "msg" + (m.sender === nickname ? " me" : "");
                    div.innerHTML = `
                        <div class="sender">${escapeHtml(m.sender)}</div>
                        <div>${escapeHtml(m.text)}</div>
                        <div class="meta">${m.time}</div>
                    `;
                    box.appendChild(div);
                });

                if (data.length > 0 && wasAtBottom) {
                    box.scrollTop = box.scrollHeight;
                }
            } catch (e) {}
        }

        async function sendMsg(e) {
            e.preventDefault();
            const input = document.getElementById("msg-input");
            const text = input.value.trim();
            if (!text || !nickname) return;
            input.value = "";

            await fetch("/api/send", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ sender: nickname, text: text })
            });
            loadMessages();
        }

        function escapeHtml(str) {
            return str.replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
        }

        updateUI();
        loadMessages();
        setInterval(loadMessages, 1000);
    </script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route("/api/messages")
def get_messages():
    after_id = request.args.get("after", 0, type=int)
    with sqlite3.connect(DB_FILE) as conn:
        rows = conn.execute(
            "SELECT id, sender, text, created_at FROM messages WHERE id > ? ORDER BY id ASC LIMIT 100",
            (after_id,)
        ).fetchall()
    return jsonify([{"id": r[0], "sender": r[1], "text": r[2], "time": r[3]} for r in rows])

@app.route("/api/send", methods=["POST"])
def send_message():
    data = request.get_json(silent=True) or {}
    sender = str(data.get("sender", "")).strip()[:25]
    text = str(data.get("text", "")).strip()[:2000]
    if not sender or not text:
        return jsonify({"ok": False}), 400
    now = datetime.now().strftime("%H:%M")
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute("INSERT INTO messages (sender, text, created_at) VALUES (?, ?, ?)", (sender, text, now))
    return jsonify({"ok": True})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", os.environ.get("SERVER_PORT", 5000)))
    app.run(host="0.0.0.0", port=port)
