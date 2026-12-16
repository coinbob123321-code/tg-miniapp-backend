import os
import logging
import requests
from flask import Flask, request, jsonify
from flask_cors import CORS

BOT_TOKEN = os.environ.get("BOT_TOKEN", "1780243393:4UChdjQWXF3Au0B1IBQtf_e8YBB6PgWLqz1")
TELEGRAM_API = os.environ.get("TELEGRAM_API", "https://my-peargram-bot.duckdns.org")

app = Flask(__name__)
CORS(app)

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)


@app.route("/health")
def health():
    return "ok", 200


@app.route("/api/me", methods=["POST"])
def me():
    try:
        r = requests.get(f"{TELEGRAM_API}/bot{BOT_TOKEN}/getMe", timeout=10).json()
        return jsonify(r)
    except requests.RequestException as e:
        log.error("getMe: %s", e)
        return jsonify({"ok": False, "description": "api unreachable"}), 502


@app.route("/api/send", methods=["POST"])
def send():
    d = request.get_json(silent=True) or {}
    chat_id = d.get("chat_id")
    text = (d.get("text") or "").strip()
    if not chat_id or not text:
        return jsonify({"ok": False, "description": "нужны chat_id и text"}), 400
    try:
        r = requests.post(
            f"{TELEGRAM_API}/bot{BOT_TOKEN}/sendMessage",
            json={"chat_id": chat_id, "text": text, "parse_mode": "HTML"},
            timeout=10,
        ).json()
        return jsonify(r)
    except requests.RequestException as e:
        log.error("sendMessage: %s", e)
        return jsonify({"ok": False, "description": "api unreachable"}), 502


@app.route("/api/updates", methods=["GET"])
def updates():
    offset = request.args.get("offset", 0)
    try:
        r = requests.get(
            f"{TELEGRAM_API}/bot{BOT_TOKEN}/getUpdates",
            params={"offset": offset, "timeout": 0},
            timeout=15,
        ).json()
        return jsonify(r)
    except requests.RequestException as e:
        log.error("getUpdates: %s", e)
        return jsonify({"ok": False, "description": "api unreachable"}), 502


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
