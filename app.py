
import os
from flask import Flask, request, jsonify, send_from_directory
from openai import OpenAI

app = Flask(__name__, static_folder="static")

client = OpenAI(
    api_key=os.environ.get("OPENAI_API_KEY")
)

@app.route("/")
def home():
    return send_from_directory("static", "index.html")

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    question = str(data.get("message", "")).strip()

    if not question:
        return jsonify({"error": "Please enter a question"}), 400

    try:
        response = client.responses.create(
            model="gpt-4.1-mini",
            instructions=(
                "You are HIMU TECHNOLOGY, a smart and helpful AI assistant. "
                "Answer questions clearly and accurately. "
                "Reply in Hindi, English, or Hinglish according to the user."
            ),
            input=question
        )

        return jsonify({
            "reply": response.output_text
        })

    except Exception:
        app.logger.exception("AI error")
        return jsonify({
            "error": "AI service is temporarily unavailable"
        }), 500
