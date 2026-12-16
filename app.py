import os
import hmac
import hashlib
import json
import logging
import requests
from urllib.parse import parse_qsl
from flask import Flask, request, jsonify
from flask_cors import CORS

# ===== НАСТРОЙКИ =====
# ⚠️ Токен скомпрометирован — перевыпустите и задайте через env!
BOT_TOKEN = os.environ.get("BOT_TOKEN", "1780243393:4UChdjQWXF3Au0B1IBQtf_e8YBB6PgWLqz1")

# Ваш собственный Telegram-сервер (API)
TELEGRAM_API = os.environ.get("TELEGRAM_API", "https://my-peargram-bot.duckdns.org")

# Публичный адрес этого бэкенда (для CORS)
PUBLIC_URL = os.environ.get("PUBLIC_URL", "https://my-peargram-bot.duckdns.org")

ALLOWED_ORIGINS = os.environ.get(
    "ALLOWED_ORIGINS",
    f"https://*.github.io,{PUBLIC_URL}"
).split(",")

VALIDATE_INIT_DATA = os.environ.get("VALIDATE_INIT_DATA", "false").lower() == "true"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": ALLOWED_ORIGINS}})


# ===== ВАЛИДАЦИЯ initData =====
def validate_init_data(init_data: str) -> bool:
    if not init_data or not BOT_TOKEN:
        return False
    try:
        pairs = dict(parse_qsl(init_data, strict_parsing=True))
    except ValueError:
        return False
    received_hash = pairs.pop("hash", None)
    if not received_hash:
        return False
    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret_key = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
    computed = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(computed, received_hash)


def check_auth():
    if not VALIDATE_INIT_DATA:
        return True
    init_data = request.headers.get("X-Init-Data", "")
    if not init_data and request.is_json:
        init_data = (request.json or {}).get("initData", "")
    if not validate_init_data(init_data):
        log.warning("initData validation failed")
        return False
    return True


# ===== ЭНДПОИНТЫ =====
@app.route("/health")
def health():
    return "ok", 200


@app.route("/api/me", methods=["POST"])
def me():
    if not check_auth():
        return jsonify({"ok": False, "description": "unauthorized"}), 401
    try:
        r = requests.get(f"{TELEGRAM_API}/bot{BOT_TOKEN}/getMe", timeout=10).json()
        return jsonify(r)
    except requests.RequestException as e:
        log.error("getMe error: %s", e)
        return jsonify({"ok": False, "description": "telegram api unreachable"}), 502


@app.route("/api/send", methods=["POST"])
def send():
    if not check_auth():
        return jsonify({"ok": False, "description": "unauthorized"}), 401

    data = request.get_json(silent=True) or {}
    chat_id = data.get("chat_id")
    text = (data.get("text") or "").strip()

    if not chat_id or not text:
        return jsonify({"ok": False, "description": "нужны chat_id и text"}), 400
    if len(text) > 4096:
        return jsonify({"ok": False, "description": "текст слишком длинный (макс 4096)"}), 400

    try:
        r = requests.post(
            f"{TELEGRAM_API}/bot{BOT_TOKEN}/sendMessage",
            json={"chat_id": chat_id, "text": text, "parse_mode": "HTML"},
            timeout=10,
        ).json()
        if not r.get("ok"):
            log.warning("sendMessage failed: %s", r.get("description"))
        return jsonify(r)
    except requests.RequestException as e:
        log.error("sendMessage error: %s", e)
        return jsonify({"ok": False, "description": "telegram api unreachable"}), 502


@app.route("/api/updates", methods=["GET"])
def updates():
    if not check_auth():
        return jsonify({"ok": False, "description": "unauthorized"}), 401

    offset = request.args.get("offset", 0)
    try:
        r = requests.get(
            f"{TELEGRAM_API}/bot{BOT_TOKEN}/getUpdates",
            params={"offset": offset, "timeout": 0},
            timeout=15,
        ).json()
        return jsonify(r)
    except requests.RequestException as e:
        log.error("getUpdates error: %s", e)
        return jsonify({"ok": False, "description": "telegram api unreachable"}), 502


@app.route("/webhook/<secret>", methods=["POST"])
def webhook(secret):
    expected = os.environ.get("WEBHOOK_SECRET", "")
    if not expected or secret != expected:
        return "forbidden", 403
    update = request.get_json(silent=True) or {}
    log.info("webhook update: %s", json.dumps(update, ensure_ascii=False)[:200])
    return "ok", 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    log.info("Starting on port %s | telegram_api=%s | validate_init_data=%s",
             port, TELEGRAM_API, VALIDATE_INIT_DATA)
    app.run(host="0.0.0.0", port=port, debug=False)
