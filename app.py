
import os
import logging
import sqlite3
import uuid

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from groq import Groq

app = Flask(__name__, static_folder="static")
CORS(app)

logging.basicConfig(level=logging.INFO)

api_key = os.environ.get("GROQ_API_KEY")
client = Groq(api_key=api_key) if api_key else None

# Database location
DB_PATH = os.environ.get(
    "DATABASE_PATH",
    os.path.join(app.root_path, "chat_history.db")
)

db_directory = os.path.dirname(os.path.abspath(DB_PATH))
os.makedirs(db_directory, exist_ok=True)


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_session
            ON chat_history(session_id)
        """)
        conn.commit()


init_db()


# WEBSITE HOME
@app.route("/", methods=["GET"])
def home():
    return send_from_directory("static", "index.html")


# HEALTH CHECK
@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "name": "ULTIMATE HIM TECHNOLOGY OF AI",
        "status": "online",
        "ai_configured": client is not None,
        "chat_history": True
    })


# LOAD ONE CONVERSATION
@app.route("/history", methods=["GET"])
def get_history():
    session_id = request.args.get("session_id", "").strip()

    if not session_id or len(session_id) > 100:
        return jsonify({"error": "Invalid session ID."}), 400

    with get_db() as conn:
        rows = conn.execute("""
            SELECT role, content, created_at
            FROM chat_history
            WHERE session_id = ?
            ORDER BY id ASC
        """, (session_id,)).fetchall()

    return jsonify({
        "history": [dict(row) for row in rows]
    })


# DELETE ONE CONVERSATION
@app.route("/history/clear", methods=["POST"])
def clear_history():
    data = request.get_json(silent=True) or {}
    session_id = str(data.get("session_id", "")).strip()

    if not session_id or len(session_id) > 100:
        return jsonify({"error": "Invalid session ID."}), 400

    with get_db() as conn:
        conn.execute(
            "DELETE FROM chat_history WHERE session_id = ?",
            (session_id,)
        )
        conn.commit()

    return jsonify({"success": True})


# AI CHAT
@app.route("/chat", methods=["POST"])
def chat():
    if not client:
        return jsonify({
            "error": "AI API key is not configured."
        }), 503

    data = request.get_json(silent=True) or {}

    message = str(data.get("message", "")).strip()
    session_id = str(data.get("session_id", "")).strip()

    if not message:
        return jsonify({
            "error": "Please enter a message."
        }), 400

    if len(message) > 10000:
        return jsonify({
            "error": "Message is too long."
        }), 400

    if not session_id or len(session_id) > 100:
        return jsonify({
            "error": "Invalid session ID."
        }), 400

    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are ULTIMATE HIM TECHNOLOGY OF AI, "
                        "a helpful and intelligent AI assistant. "
                        "Give clear and useful answers. "
                        "Reply in the same language as the user."
                    )
                },
                {
                    "role": "user",
                    "content": message
                }
            ],
            temperature=0.7,
            max_tokens=1024
        )

        reply = response.choices[0].message.content or ""

        with get_db() as conn:
            conn.executemany("""
                INSERT INTO chat_history
                (session_id, role, content)
                VALUES (?, ?, ?)
            """, [
                (session_id, "user", message),
                (session_id, "assistant", reply)
            ])
            conn.commit()

        return jsonify({
            "reply": reply,
            "session_id": session_id
        })

    except Exception:
        app.logger.exception("Groq API error")
        return jsonify({
            "error": "AI service is temporarily unavailable. Please try again."
        }), 503


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000))
    )
