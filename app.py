import os
import requests
from flask import Flask, request, jsonify
from flask_cors import CORS

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
API = f"https://api.telegram.org/bot{BOT_TOKEN}"

app = Flask(__name__)
CORS(app)

@app.route("/health")
def health():
    return "ok"

@app.route("/api/me", methods=["POST"])
def me():
    r = requests.get(f"{API}/getMe", timeout=10).json()
    return jsonify(r)

@app.route("/api/send", methods=["POST"])
def send():
    d = request.json
    chat_id = d.get("chat_id")
    text = d.get("text", "")
    if not chat_id or not text:
        return jsonify({"ok": False, "description": "缺少 chat_id 或 text"}), 400
    r = requests.post(
        f"{API}/sendMessage",
        json={"chat_id": chat_id, "text": text, "parse_mode": "HTML"},
        timeout=10,
    ).json()
    return jsonify(r)

@app.route("/api/updates", methods=["GET"])
def updates():
    offset = request.args.get("offset", 0)
    r = requests.get(
        f"{API}/getUpdates",
        params={"offset": offset, "timeout": 0},
        timeout=15,
    ).json()
    return jsonify(r)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
