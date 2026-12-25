

import os
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from openai import OpenAI

app = Flask(__name__, static_folder="static")

# Allow website to connect to backend
CORS(app)

@app.route("/")
def home():
    return send_from_directory("static", "index.html")

@app.route("/health")
def health():
    return jsonify({"status": "HIMU AI backend is running"})

@app.route("/chat", methods=["POST"])
def chat():

    data = request.get_json(silent=True) or {}
    question = str(data.get("message", "")).strip()

    if not question:
        return jsonify({"error": "Please enter a question"}), 400

    api_key = os.environ.get("OPENAI_API_KEY")

    if not api_key:
        return jsonify({
            "error": "OPENAI_API_KEY is missing in Render"
        }), 500

    try:
        client = OpenAI(api_key=api_key)

        response = client.responses.create(
            model="gpt-4.1-mini",
            instructions=(
                "You are HIMU TECHNOLOGY, a smart and helpful AI assistant. "
                "Answer clearly and accurately. "
                "Reply in Hindi, English, or Hinglish "
                "according to the user's language."
            ),
            input=question
        )

        return jsonify({
            "reply": response.output_text
        })

    except Exception:
        app.logger.exception("AI ERROR")
        return jsonify({
            "error": "AI service error. Check Render logs."
        }), 500


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000))
    )
