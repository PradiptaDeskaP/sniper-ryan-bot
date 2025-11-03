# telegram_bot.py
import json
import os
import requests

# Ambil dari environment variable untuk keamanan
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "8398816801:AAF78cisIR3XaJCiQQgRRfa6HB5Bm527guk")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "1087807405")
ALERT_LOG_FILE = "telegram_alerts_sent.json"

def load_sent_alerts():
    if os.path.exists(ALERT_LOG_FILE):
        try:
            with open(ALERT_LOG_FILE, 'r') as f:
                data = json.load(f)
                return set(data.get("tickers", []))
        except:
            return set()
    return set()

def save_sent_alert(ticker):
    alerts = load_sent_alerts()
    alerts.add(ticker)
    with open(ALERT_LOG_FILE, 'w') as f:
        json.dump({"tickers": list(alerts)}, f)

def send_telegram_message(message):
    try:
        url = f"https://api.telegram.org/bot  {TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = {
            "chat_id": TELEGRAM_CHAT_ID,
            "text": message,
            "parse_mode": "HTML"
        }
        response = requests.post(url, json=payload, timeout=10)
        if response.status_code == 200:
            print("✅ Alert Telegram terkirim.")
        else:
            print(f"❌ Gagal kirim Telegram: {response.text}")
    except Exception as e:
        print(f"⚠ Error Telegram: {e}")