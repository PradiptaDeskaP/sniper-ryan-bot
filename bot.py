# bot.py
import os
import json
import threading
import time
from datetime import datetime
from flask import Flask, request
import yfinance as yf
import telegram
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters
from telegram_bot import send_telegram_message, save_sent_alert, load_sent_alerts
from dotenv import load_dotenv
import pandas as pd
import numpy as np
from scipy.signal import argrelextrema
from main import IHSG_STOCKS, SNP500_STOCKS, CRYPTO_SYMBOLS, detect_market
load_dotenv()

# Logika Tradingnya 


from main import (
    scan_and_rank_open_positions,
    scan_and_rank_open_positions_by_market,
    process_single_stock_20years,
    fetch_daily_data,
    generate_signals_daily,
    calculate_profit_probability_score,
    IHSG_STOCKS, SNP500_STOCKS, CRYPTO_SYMBOLS,
    detect_market
)

#  KONFIGURASI
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
USER_ALERTS_FILE = "user_alerts.json"
USER_SESSION_FILE = "user_sessions.json"
PORTFOLIO_ALARMS_FILE = "portfolio_alarms.json"
PRICE_ALERTS_FILE = "price_alerts.json"

bot = telegram.Bot(token=TELEGRAM_TOKEN)

#  MANAJEMEN NOTIFIKASI PER PENGGUNA
def load_user_alerts():
    if os.path.exists(USER_ALERTS_FILE):
        try:
            with open(USER_ALERTS_FILE, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"⚠ Error load user alerts: {e}")
            return {}
    return {}
def load_price_alerts():
    if os.path.exists(PRICE_ALERTS_FILE):
        try:
            with open(PRICE_ALERTS_FILE, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"⚠ Error load price alerts: {e}")
            return {}
    return {}

def save_price_alert(user_id, chat_id, ticker, target_price):
    alerts = load_price_alerts()
    if user_id not in alerts:
        alerts[user_id] = {"chat_id": str(chat_id), "alerts": {}}
    alerts[user_id]["alerts"][ticker] = float(target_price)
    with open(PRICE_ALERTS_FILE, 'w') as f:
        json.dump(alerts, f, indent=2)

def remove_price_alert(user_id, ticker):
    alerts = load_price_alerts()
    if user_id in alerts and ticker in alerts[user_id]["alerts"]:
        del alerts[user_id]["alerts"][ticker]
        with open(PRICE_ALERTS_FILE, 'w') as f:
            json.dump(alerts, f, indent=2)
        return True
    return False

def save_user_alert(user_id, chat_id, ticker):
    data = load_user_alerts()
    if user_id not in data:
        data[user_id] = {"chat_id": str(chat_id), "tickers": []}
    if ticker not in data[user_id]["tickers"]:
        data[user_id]["tickers"].append(ticker)
        with open(USER_ALERTS_FILE, 'w') as f:
            json.dump(data, f)
    return True

def remove_user_alert(user_id, ticker):
    try:
        data = load_user_alerts()
        if user_id in data and ticker in data[user_id]["tickers"]:
            data[user_id]["tickers"].remove(ticker)
            with open(USER_ALERTS_FILE, 'w') as f:
                json.dump(data, f, indent=2)
            return True
        return False
    except Exception as e:
        print(f"⚠ Error menghapus alert: {e}")
        return False

def load_portfolio_alarms():
    if os.path.exists(PORTFOLIO_ALARMS_FILE):
        try:
            with open(PORTFOLIO_ALARMS_FILE, 'r') as f:
                return json.load(f)
        except:
            return {}
    return {}
def alarm_portfolio(update, context):
    if len(context.args) != 2:
        update.message.reply_text(
            "❌ Gunakan: /alarm_portfolio <code>TICKER</code> <code>HARGA_BELI</code>\n"
            "Contoh:\n"
            "• IHSG: /alarm_portfolio BBCA 7000\n"
            "• SNP500: /alarm_portfolio AAPL 150\n"
            "• Crypto: /alarm_portfolio BTC 30000",
            parse_mode='HTML'
        )
        return

    ticker_input = context.args[0].upper()
    try:
        avd_price = float(context.args[1])
    except ValueError:
        update.message.reply_text("❌ Harga harus berupa angka (misal: 7000 atau 7000.5).")
        return

    # Normalisasi ticker
    if ticker_input in [s.replace('.JK', '') for s in IHSG_STOCKS]:
        ticker = ticker_input + '.JK'
    elif ticker_input in SNP500_STOCKS:
        ticker = ticker_input
    elif ticker_input in [s.replace('-USD', '') for s in CRYPTO_SYMBOLS]:
        ticker = ticker_input + '-USD'
    else:
        ticker = ticker_input

    # Validasi
    if detect_market(ticker) is None:
        update.message.reply_text(
            f"❌ Simbol <code>{ticker_input}</code> tidak valid atau tidak didukung.",
            parse_mode='HTML'
        )
        return

    user_id = str(update.effective_user.id)
    chat_id = update.effective_chat.id
    save_portfolio_alarm(user_id, chat_id, ticker, avd_price)

    update.message.reply_text(
        f"✅ <b>Alarm portofolio berhasil diaktifkan!</b>\n\n"
        f"📊 <b>Saham</b>: <code>{ticker}</code>\n"
        f"💰 <b>Harga Beli</b>: {format_price(avd_price, ticker)}\n\n"
        f"🔔 Anda akan menerima notifikasi jika:\n"
        f"• Harga naik ≥10% (dan setiap +5% setelahnya)\n"
        f"• Harga turun ≤-10% (dan setiap -5% setelahnya)\n\n"
        f"📌 <b>Menu:</b>\n"
        f"/start — Kembali ke menu utama\n"
        f"/alarm_portfolio <code>TICKER</code> <code>HARGA</code> — Tambah saham lain\n"
        f"/list_alert — Lihat notifikasi aktif",
        parse_mode='HTML'
    )
    
    
def save_portfolio_alarm(user_id, chat_id, ticker, avd_price):
    alarms = load_portfolio_alarms()
    if user_id not in alarms:
        alarms[user_id] = {"chat_id": str(chat_id), "stocks": {}}
    alarms[user_id]["stocks"][ticker] = {
        "avd_price": float(avd_price),
        "last_notified_level": 0  # 0 = belum pernah notifikasi
    }
    with open(PORTFOLIO_ALARMS_FILE, 'w') as f:
        json.dump(alarms, f, indent=2)
        
def edit_portfolio_alarm(user_id, ticker, new_price):
    """Edit hanya harga beli, tidak boleh ganti ticker. Pertahankan last_notified_level."""
    alarms = load_portfolio_alarms()
    if user_id in alarms and ticker in alarms[user_id]["stocks"]:
        # Ambil data lama (termasuk last_notified_level)
        old_data = alarms[user_id]["stocks"][ticker]
        # Pastikan old_data adalah dict (bukan float lama)
        if isinstance(old_data, dict):
            last_level = old_data.get("last_notified_level", 0)
        else:
            # Jika data lama masih float (dari versi sebelumnya), reset ke 0
            last_level = 0

        # Simpan ulang dengan struktur baru
        alarms[user_id]["stocks"][ticker] = {
            "avd_price": float(new_price),
            "last_notified_level": last_level  # ← Pertahankan level notifikasi
        }
        with open(PORTFOLIO_ALARMS_FILE, 'w') as f:
            json.dump(alarms, f, indent=2)
        return True
    return False

def editalarm_portfolio(update, context):
    if len(context.args) != 2:
        update.message.reply_text(
            "❌ Gunakan: /editalarm_portfolio <code>TICKER</code> <code>HARGA_BARU</code>\n"
            "Contoh: /editalarm_portfolio BBCA 7500",
            parse_mode='HTML'
        )
        return

    ticker_input = context.args[0].upper()
    try:
        new_price = float(context.args[1])
    except ValueError:
        update.message.reply_text("❌ Harga harus berupa angka (misal: 7500).")
        return

    # Normalisasi ticker (sama seperti di /alarm_portfolio)
    if ticker_input in [s.replace('.JK', '') for s in IHSG_STOCKS]:
        ticker = ticker_input + '.JK'
    elif ticker_input in SNP500_STOCKS:
        ticker = ticker_input
    elif ticker_input in [s.replace('-USD', '') for s in CRYPTO_SYMBOLS]:
        ticker = ticker_input + '-USD'
    else:
        ticker = ticker_input

    user_id = str(update.effective_user.id)
    alarms = load_portfolio_alarms()

    if user_id not in alarms or ticker not in alarms[user_id]["stocks"]:
        update.message.reply_text(
            f"ℹ️ Saham <code>{ticker}</code> belum ada di daftar alarm portofolio Anda.\n"
            f"Gunakan /alarm_portfolio untuk menambahkannya terlebih dahulu.",
            parse_mode='HTML'
        )
        return

    if edit_portfolio_alarm(user_id, ticker, new_price):
        old_price = alarms[user_id]["stocks"][ticker]["avd_price"]
        update.message.reply_text(
            f"✅ <b>Harga beli untuk {ticker} berhasil diperbarui!</b>\n\n"
            f"📊 <b>Saham</b>: <code>{ticker}</code>\n"
            f"💰 <b>Harga Lama</b>: {format_price(old_price, ticker)}\n"
            f"💵 <b>Harga Baru</b>: {format_price(new_price, ticker)}\n\n"
            f"📌 <b>Menu:</b>\n"
            f"/start — Kembali ke menu utama\n"
            f"/editalarm_portfolio <code>TICKER</code> <code>HARGA</code> — Edit saham lain\n"
            f"/deletealarm_portfolio <code>TICKER</code> — Hapus alarm",
            parse_mode='HTML'
        )
    else:
        update.message.reply_text(
            f"❌ Gagal memperbarui harga untuk <code>{ticker}</code>. Silakan coba lagi.",
            parse_mode='HTML'
        )
def deletealarm_portfolio(update, context):
    if len(context.args) != 1:
        update.message.reply_text(
            "❌ Gunakan: /deletealarm_portfolio <code>TICKER</code>\n"
            "Contoh: /deletealarm_portfolio BBCA",
            parse_mode='HTML'
        )
        return

    ticker_input = context.args[0].upper()

    # Normalisasi ticker
    if ticker_input in [s.replace('.JK', '') for s in IHSG_STOCKS]:
        ticker = ticker_input + '.JK'
    elif ticker_input in SNP500_STOCKS:
        ticker = ticker_input
    elif ticker_input in [s.replace('-USD', '') for s in CRYPTO_SYMBOLS]:
        ticker = ticker_input + '-USD'
    else:
        ticker = ticker_input

    user_id = str(update.effective_user.id)

    if remove_portfolio_alarm(user_id, ticker):
        update.message.reply_text(
            f"🗑️ <b>Alarm portofolio untuk {ticker} berhasil dihapus!</b>\n\n"
            f"📌 <b>Menu:</b>\n"
            f"/start — Kembali ke menu utama\n"
            f"/alarm_portfolio <code>TICKER</code> <code>HARGA</code> — Tambah alarm baru\n"
            f"/list_alert — Lihat notifikasi sinyal BUY/SELL",
            parse_mode='HTML'
        )
    else:
        update.message.reply_text(
            f"ℹ️ Saham <code>{ticker}</code> tidak ditemukan di daftar alarm Anda.\n"
            f"Gunakan /start untuk melihat semua perintah.",
            parse_mode='HTML'
        )
def remove_portfolio_alarm(user_id, ticker):
    alarms = load_portfolio_alarms()
    if user_id in alarms and ticker in alarms[user_id]["stocks"]:
        del alarms[user_id]["stocks"][ticker]
        with open(PORTFOLIO_ALARMS_FILE, 'w') as f:
            json.dump(alarms, f, indent=2)
        return True
    return False

def listalarm_portfolio(update, context):
    user_id = str(update.effective_user.id)
    alarms = load_portfolio_alarms()
    
    if user_id not in alarms or not alarms[user_id]["stocks"]:
        message = (
            "ℹ️ Anda belum mengaktifkan alarm portofolio untuk saham/aset apa pun.\n\n"
            "📌 <b>Menu:</b>\n"
            "/start — Kembali ke menu utama\n"
            "/alarm_portfolio <code>TICKER</code> <code>HARGA</code> — Atur alarm baru"
        )
    else:
        stocks = alarms[user_id]["stocks"]
        alarm_list = []
        for ticker, data in stocks.items():
            avd_price = data["avd_price"]
            formatted_price = format_price(avd_price, ticker)
            alarm_list.append(f"• <code>{ticker}</code> — Harga Beli: {formatted_price}")
        
        alarms_text = "\n".join(alarm_list)
        message = (
            "🔔 <b>Alarm Portofolio Aktif:</b>\n"
            f"{alarms_text}\n\n"
            "📌 <b>Menu:</b>\n"
            "/start — Kembali ke menu utama\n"
            "/alarm_portfolio <code>TICKER</code> <code>HARGA</code> — Tambah alarm baru\n"
            "/editalarm_portfolio <code>TICKER</code> <code>HARGA</code> — Edit harga beli\n"
            "/deletealarm_portfolio <code>TICKER</code> — Hapus alarm"
        )
    
    update.message.reply_text(message, parse_mode='HTML')
    
    
def check_portfolio_alarms():
    alarms = load_portfolio_alarms()
    if not alarms:
        return

    updated_alarms = False  # Flag untuk menandai apakah perlu simpan ulang

    for user_id, data in alarms.items():
        chat_id = data.get("chat_id")
        stocks = data.get("stocks", {})

        if not chat_id or not isinstance(stocks, dict):
            continue

        for ticker, stock_data in list(stocks.items()):  # gunakan list() untuk aman saat iterasi
            # 🔧 PENANGANAN KOMPATIBILITAS: cek apakah stock_data adalah float (format lama)
            if isinstance(stock_data, (int, float)):
                # Konversi format lama ke format baru
                avd_price = float(stock_data)
                last_notified = 0
                # Simpan ulang dalam format baru
                stocks[ticker] = {
                    "avd_price": avd_price,
                    "last_notified_level": last_notified
                }
                updated_alarms = True
                print(f"🔄 Mengonversi data lama untuk {ticker} ke format baru.")
            elif isinstance(stock_data, dict):
                avd_price = stock_data.get("avd_price")
                last_notified = stock_data.get("last_notified_level", 0)
                # Validasi minimal
                if avd_price is None:
                    print(f"⚠️ Data tidak valid untuk {ticker}, lewati.")
                    continue
            else:
                print(f"⚠️ Format data tidak dikenali untuk {ticker}, lewati.")
                continue

            try:
                ticker_obj = yf.Ticker(ticker)
                hist = ticker_obj.history(period="1d")
                if hist.empty:
                    continue
                current_price = hist['Close'].iloc[-1]
                change_pct = ((current_price - avd_price) / avd_price) * 100

                should_notify = False
                new_level = last_notified
                currency = get_currency_symbol(ticker)

                if change_pct >= 10:
                    
                    level = int((change_pct - 10) // 5) * 5 + 10
                    if level > last_notified:
                        should_notify = True
                        new_level = level
                        message = (
                            f"📈 <b>ALARM PORTOFOLIO — KENAIKAN</b>\n"
                            f"<b>Saham</b>: {ticker}\n"
                            f"<b>Harga Beli</b>: {format_price(avd_price, ticker)}\n"
                            f"<b>Harga Sekarang</b>: {format_price(current_price, ticker)}\n"
                            f"<b>Total Kenaikan</b>: +{change_pct:.2f}%\n"
                            f"✅ Telah mencapai level: +{level}%"
                        )
                elif change_pct <= -10:
                    level = int((abs(change_pct) - 10) // 5) * 5 + 10
                    negative_level = -level
                    if negative_level < last_notified:
                        should_notify = True
                        new_level = negative_level
                        message = (
                            f"📉 <b>ALARM PORTOFOLIO — PENURUNAN</b>\n"
                            f"<b>Saham</b>: {ticker}\n"
                            f"<b>Harga Beli</b>: {format_price(avd_price, ticker)}\n"
                            f"<b>Harga Sekarang</b>: {format_price(current_price, ticker)}\n"
                            f"<b>Total Penurunan</b>: -{abs(change_pct):.2f}%\n"
                            f"⚠️ Telah mencapai level: -{level}%"
                        )

                if should_notify:
                    bot.send_message(chat_id=chat_id, text=message, parse_mode='HTML')
                    stocks[ticker]["last_notified_level"] = new_level
                    updated_alarms = True
                    print(f"✅ Alarm portofolio terkirim ke {chat_id} untuk {ticker}")

            except Exception as e:
                print(f"⚠ Error cek harga {ticker}: {e}")

    # Simpan ulang hanya jika ada perubahan (konversi format atau update level)
    if updated_alarms:
        with open(PORTFOLIO_ALARMS_FILE, 'w') as f:
            json.dump(alarms, f, indent=2)
                
# MANAJEMEN SESI UNTUK /alert_saham
def load_user_sessions():
    if os.path.exists(USER_SESSION_FILE):
        try:
            with open(USER_SESSION_FILE, 'r') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_user_session(user_id, data):
    sessions = load_user_sessions()
    sessions[user_id] = data
    with open(USER_SESSION_FILE, 'w') as f:
        json.dump(sessions, f)

def clear_user_session(user_id):
    sessions = load_user_sessions()
    if user_id in sessions:
        del sessions[user_id]
        try:
            with open(USER_SESSION_FILE, 'w') as f:
                json.dump(sessions, f)
        except Exception as e:
            print(f"⚠ Gagal simpan session: {e}")

# HANDLER PERINTAH
def start(update, context):
    user_id = str(update.effective_user.id)
    chat_id = str(update.effective_chat.id)
    
    # Simpan user sebagai "aktif" (tanpa perlu ticker spesifik)
    data = load_user_alerts()
    if user_id not in data:
        data[user_id] = {"chat_id": chat_id, "tickers": []}  # tickers tetap kosong
        with open(USER_ALERTS_FILE, 'w') as f:
            json.dump(data, f)
    msg = (
        "👋 Selamat datang di <b>Bot 'Sniper Ryan'</b>!\n\n"
        "Berikut perintah yang tersedia:\n"
        "/alert_saham — Pilih saham dengan sinyal BUY\n"
        "/analyze <code>TICKER</code> — Analisis 20 tahun (contoh: /analyze BBCA)\n"
        "/setalert <code>TICKER</code> — Aktifkan notifikasi otomatis (contoh: /setalert TLKM)\n"
        "/list_alert — Lihat saham yang diaktifkan\n"
        "/delete_alert <code>TICKER</code> — Nonaktifkan notifikasi (contoh: /delete_alert UNVR)\n"
        "/alarm_portfolio <code>TICKER</code> <code>HARGA</code> — Atur alarm portofolio (contoh: /alarm_portfolio BBCA 7000)\n"
        "/listalarm_portfolio — Lihat daftar alarm portofolio aktif\n"
        "/editalarm_portfolio <code>TICKER</code> <code>HARGA</code> — Edit harga beli\n"
        "/deletealarm_portfolio <code>TICKER</code> — Hapus alarm portofolio\n"
        "/cancel — Kembali ke menu ini\n"
        "/exit — Keluar dari semua menu"
    )
    update.message.reply_text(msg, parse_mode='HTML')

def calculate_technical_analysis(ticker):
    """
    Menghasilkan analisis teknikal lengkap sesuai standar profesional.
    Mengembalikan dictionary dengan semua komponen analisis.
    """
    try:
        # === Ambil data 90 hari dengan auto_adjust=False ===
        data = yf.download(
            ticker,
            period="90d",
            interval="1d",
            auto_adjust=False,  # ← Penting: hindari MultiIndex
            prepost=False
            
            
        )
        
        # === Normalisasi kolom jika MultiIndex ===
        if isinstance(data.columns, pd.MultiIndex):
            data.columns = [col[0] for col in data.columns]
        
        # === Validasi data kosong ===
        if len(data) == 0 or data.empty:
            return None
        
        # Pastikan kolom wajib ada
        required_cols = ['Open', 'High', 'Low', 'Close']
        if not all(col in data.columns for col in required_cols):
            return None
        
        close = data['Close']
        high = data['High']
        low = data['Low']
        current_price = close.iloc[-1]
        
        # === EMA 13 & EMA 21 ===
        ema13 = close.ewm(span=13, adjust=False).mean().iloc[-1]
        ema21 = close.ewm(span=21, adjust=False).mean().iloc[-1]
        ema13_dev = ((current_price - ema13) / ema13) * 100
        ema21_dev = ((current_price - ema21) / ema21) * 100
        
        # === Trend ===
        if ema13 > ema21 and current_price > ema13:
            trend = "BULLISH"
        elif ema13 < ema21 and current_price < ema13:
            trend = "BEARISH"
        else:
            trend = "SIDEWAYS"
        
        # === Support & Resistance (Swing 30 hari) ===
        recent = data.tail(30)
        local_max = argrelextrema(recent['High'].values, np.greater, order=3)[0]
        local_min = argrelextrema(recent['Low'].values, np.less, order=3)[0]
        
        resistances = sorted(recent['High'].iloc[local_max].unique(), reverse=True)
        supports = sorted(recent['Low'].iloc[local_min].unique())
        
        resistance = resistances[0] if resistances else current_price * 1.05
        support = supports[-1] if supports else current_price * 0.95
        
        # === Fibonacci Retracement ===
        swing_high = recent['High'].max()
        swing_low = recent['Low'].min()
        if swing_high <= swing_low:
            swing_high = current_price * 1.1
            swing_low = current_price * 0.9
        
        fib_levels = {
            "23.6%": swing_low + 0.764 * (swing_high - swing_low),
            "38.2%": swing_low + 0.618 * (swing_high - swing_low),
            "50.0%": (swing_high + swing_low) / 2,
            "61.8%": swing_low + 0.382 * (swing_high - swing_low),
            "78.6%": swing_low + 0.214 * (swing_high - swing_low)
        }
        
        # Posisi harga relatif terhadap Fib
        fib_keys = sorted(fib_levels.items(), key=lambda x: x[1], reverse=True)
        position_desc = "Above 23.6%"
        for i, (level, price) in enumerate(fib_keys):
            if current_price <= price:
                if i == len(fib_keys) - 1:
                    position_desc = "Below 78.6% (Critical support broken)"
                else:
                    next_level = fib_keys[i+1][1]
                    if current_price > next_level:
                        position_desc = f"Between {fib_keys[i+1][0]} and {level}"
                        break
            else:
                break
        
        zone = "📊 Neutral Zone - Wait for clear signal"
        if current_price < fib_levels["78.6%"]:
            zone = "⚠️ Oversold Zone - Potential Buy"
        elif current_price > fib_levels["23.6%"]:
            zone = "📈 Overbought Zone - Potential Sell"
        
        # === RSI (14-hari) ===
        delta = close.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        current_rsi = rsi.iloc[-1]
        
        if current_rsi >= 70:
            rsi_status = "Overbought"
        elif current_rsi <= 30:
            rsi_status = "Oversold"
        else:
            rsi_status = "Neutral"
        
        # Deteksi Divergensi Sederhana
        divergence = "None detected"
        if len(rsi) >= 5:
            price_series = close.iloc[-5:]
            rsi_series = rsi.iloc[-5:]
            price_low = price_series.min()
            rsi_low = rsi_series.min()
            price_high = price_series.max()
            rsi_high = rsi_series.max()
            
            if close.iloc[-1] < price_low and rsi.iloc[-1] > rsi_low:
                divergence = "Bullish Divergence"
            elif close.iloc[-1] > price_high and rsi.iloc[-1] < rsi_high:
                divergence = "Bearish Divergence"
        
        # === Strategi Rekomendasi ===
        action = "Hold"
        confidence = "Low"
        buy_zone = ""
        take_profit = ""
        stop_loss = ""
        
        if trend == "BEARISH" and rsi_status == "Oversold" and current_price < fib_levels["78.6%"]:
            action = "Consider Buy"
            confidence = "Medium"
            buy_zone = f"Support zone: {format_price(fib_levels['78.6%'], ticker)}"
            take_profit = f"TP1: {format_price(fib_levels['61.8%'], ticker)} | TP2: {format_price(fib_levels['50.0%'], ticker)}"
            stop_loss = f"Below 78.6%: {format_price(fib_levels['78.6%'] * 0.95, ticker)}"
        elif trend == "BULLISH" and rsi_status == "Overbought" and current_price > fib_levels["23.6%"]:
            action = "Consider Sell"
            confidence = "Medium"
            take_profit = f"Near resistance: {format_price(resistance, ticker)}"
            stop_loss = f"Below EMA21: {format_price(ema21, ticker)}"
        
        return {
            "ticker": ticker,
            "current_price": current_price,
            "trend": trend,
            "ema13": ema13,
            "ema21": ema21,
            "ema13_dev": ema13_dev,
            "ema21_dev": ema21_dev,
            "resistance": resistance,
            "support": support,
            "fib_levels": fib_levels,
            "fib_position": position_desc,
            "fib_zone": zone,
            "rsi": current_rsi,
            "rsi_status": rsi_status,
            "divergence": divergence,
            "action": action,
            "confidence": confidence,
            "buy_zone": buy_zone,
            "take_profit": take_profit,
            "stop_loss": stop_loss
        }
    
    except Exception as e:
        print(f"⚠ Error analisis teknikal {ticker}: {e}")
        return None
def detect_bullish_retest_strategy(ticker):
    """
    Deteksi sinyal bullish berdasarkan:
    - Close > EMA13 atau retest EMA13
    - Harga di zona Fibonacci 61.8% - 78.6%
    - Volume > rata-rata 20 hari
    - RSI ≤ 30 (oversold)
    """
    try:
        # Ambil data 90 hari
        data = yf.download(ticker, period="90d", interval="1d", auto_adjust=False)
        if data.empty or len(data) < 21:
            return None

        # Normalisasi kolom jika MultiIndex
        if isinstance(data.columns, pd.MultiIndex):
            data.columns = [col[0] for col in data.columns]

        close = data['Close']
        high = data['High']
        low = data['Low']
        volume = data['Volume']
        current_price = close.iloc[-1]
        current_ema13 = close.ewm(span=13, adjust=False).mean().iloc[-1]

        # Pastikan skalar dan valid
        if pd.isna(current_price) or pd.isna(current_ema13):
            return None
        current_price = float(current_price)
        current_ema13 = float(current_ema13)

        # === 1. EMA 13 ===
        if current_price <= current_ema13:
            if abs(current_price - current_ema13) / current_ema13 > 0.005:
                return None

        # === 2. Fibonacci Retracement ===
        recent = data.tail(30)
        if recent.empty:
            return None

        swing_high = float(recent['High'].max())
        swing_low = float(recent['Low'].min())
        if swing_high <= swing_low:
            return None

        fib_618 = swing_low + 0.382 * (swing_high - swing_low)
        fib_786 = swing_low + 0.214 * (swing_high - swing_low)

        if not (fib_786 <= current_price <= fib_618):
            return None

        # === 3. Volume > rata-rata 20 hari ===
        volume_series = pd.to_numeric(volume, errors='coerce').dropna()
        if len(volume_series) < 21:
            return None
        avg_volume_20 = float(volume_series.iloc[-21:-1].mean())
        current_volume = float(volume_series.iloc[-1])

        if current_volume <= avg_volume_20:
            return None

        # === 4. RSI ≤ 30 ===
        delta = close.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        current_rsi = float(rsi.iloc[-1])

        if current_rsi > 30:
            return None

        return {
            "ticker": ticker,
            "price": current_price,
            "ema13": current_ema13,
            "fib_618": fib_618,
            "fib_786": fib_786,
            "volume": current_volume,
            "avg_volume_20": avg_volume_20,
            "rsi": current_rsi
        }

    except Exception as e:
        print(f"⚠ Error deteksi Bullish Retest {ticker}: {e}")
        return None

def bullish_retest_scanner():
    """Scan setiap 10 menit untuk sinyal Bullish Retest Strategy."""
    sent_alerts = set()  # Hindari duplikasi
    
    while True:
        try:
            print(f"\n🔍 Pemindaian Bullish Retest: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            all_tickers = []
            all_tickers.extend(IHSG_STOCKS)
            all_tickers.extend(SNP500_STOCKS)
            all_tickers.extend(CRYPTO_SYMBOLS)
            
            for ticker in all_tickers:
                alert_key = f"bullish_retest_{ticker}"
                if alert_key in sent_alerts:
                    continue
                
                analysis = detect_bullish_retest_strategy(ticker)
                if analysis is None:
                    continue
                
                # Kirim ke semua user aktif
                user_data = load_user_alerts()
                for user_id, info in user_data.items():
                    chat_id = info["chat_id"]
                    try:
                        message = (
                            f"📈 <b>BULLISH RETEST ALERT!</b> 📈\n"
                            f"<b>Aset</b>: {ticker}\n"
                            f"<b>Harga</b>: {format_price(analysis['price'], ticker)}\n\n"
                            f"✅ <b>Konfirmasi Sinyal</b>:\n"
                            f"• Close > EMA13 ({format_price(analysis['ema13'], ticker)})\n"
                            f"• Harga di zona beli Fibonacci (61.8% - 78.6%)\n"
                            f"• Volume ({analysis['volume']:,.0f}) > Rata-rata 20H ({analysis['avg_volume_20']:,.0f})\n"
                            f"• RSI: {analysis['rsi']:.1f} (Oversold)\n\n"
                            f"🚀 <b>Aksi</b>: Pertimbangkan BUY dengan manajemen risiko."
                        )
                        bot.send_message(chat_id=chat_id, text=message, parse_mode='HTML')
                        print(f"✅ Bullish Retest alert dikirim untuk {ticker} ke {chat_id}")
                        sent_alerts.add(alert_key)
                    except Exception as e:
                        print(f"❌ Gagal kirim Bullish Retest ke {chat_id}: {e}")
            
            time.sleep(10 * 60)  # 10 menit
        except Exception as e:
            print(f"❗ Error di bullish_retest_scanner: {e}")
            time.sleep(10 * 60)
                       
def price_alert_scanner():
    """Scan setiap 2 menit untuk cek harga target."""
    triggered_alerts = set()  # Cache lokal: "user_id_ticker"
    
    while True:
        try:
            alerts = load_price_alerts()
            if not alerts:
                time.sleep(120)
                continue

            for user_id, data in alerts.items():
                chat_id = data["chat_id"]
                for ticker, target_price in data["alerts"].items():
                    cache_key = f"{user_id}_{ticker}"
                    if cache_key in triggered_alerts:
                        continue  # Sudah dikirim

                    try:
                        ticker_obj = yf.Ticker(ticker)
                        hist = ticker_obj.history(period="1d")
                        if hist.empty:
                            continue
                        current_price = hist['Close'].iloc[-1]

                        # Cek apakah harga menyentuh target (±0.5% toleransi)
                        tolerance = 0.005  # 0.5%
                        if abs(current_price - target_price) <= (target_price * tolerance):
                            message = (
                                f"🎯 <b>HARGA TARGET TERCAPAI!</b>\n"
                                f"<b>Aset</b>: {ticker}\n"
                                f"<b>Harga Target</b>: {format_price(target_price, ticker)}\n"
                                f"<b>Harga Sekarang</b>: {format_price(current_price, ticker)}\n"
                                f"✅ Saatnya ambil keputusan!"
                            )
                            bot.send_message(chat_id=chat_id, text=message, parse_mode='HTML')
                            triggered_alerts.add(cache_key)
                            print(f"✅ Harga target tercapai untuk {ticker} (user {user_id})")
                    except Exception as e:
                        print(f"⚠ Error cek harga {ticker}: {e}")

            time.sleep(120)  # 2 menit
        except Exception as e:
            print(f"❗ Error di price_alert_scanner: {e}")
            time.sleep(120)
            
def setalert(update, context):
    if len(context.args) != 2:
        update.message.reply_text(
            "❌ Gunakan: /setalert <code>TICKER</code> <code>HARGA_TARGET</code>\n"
            "Contoh:\n"
            "• IHSG: /setalert BBCA 7000\n"
            "• SNP500: /setalert AAPL 150\n"
            "• Crypto: /setalert BTC 30000",
            parse_mode='HTML'
        )
        return

    ticker_input = context.args[0].upper()
    try:
        target_price = float(context.args[1])
    except ValueError:
        update.message.reply_text("❌ Harga harus berupa angka (misal: 7000 atau 150.5).")
        return

    # Normalisasi ticker
    if ticker_input in [s.replace('.JK', '') for s in IHSG_STOCKS]:
        ticker = ticker_input + '.JK'
    elif ticker_input in SNP500_STOCKS:
        ticker = ticker_input
    elif ticker_input in [s.replace('-USD', '') for s in CRYPTO_SYMBOLS]:
        ticker = ticker_input + '-USD'
    else:
        ticker = ticker_input

    # Validasi market
    if detect_market(ticker) is None:
        update.message.reply_text(
            f"❌ Simbol <code>{ticker_input}</code> tidak valid.",
            parse_mode='HTML'
        )
        return

    user_id = str(update.effective_user.id)
    chat_id = update.effective_chat.id
    save_price_alert(user_id, chat_id, ticker, target_price)

    update.message.reply_text(
        f"✅ <b>Notifikasi harga target berhasil diaktifkan!</b>\n\n"
        f"📊 <b>Aset</b>: <code>{ticker}</code>\n"
        f"🎯 <b>Harga Target</b>: {format_price(target_price, ticker)}\n\n"
        f"🔔 Anda akan menerima notifikasi saat harga mencapai target ini.\n\n"
        f"📌 <b>Menu:</b>\n"
        f"/list_alert — Lihat daftar harga target\n"
        f"/delete_alert <code>TICKER</code> — Hapus target",
        parse_mode='HTML'
    )
def list_alert(update, context):
    user_id = str(update.effective_user.id)
    alerts = load_price_alerts()
    if user_id in alerts and alerts[user_id]["alerts"]:
        alert_list = []
        for ticker, price in alerts[user_id]["alerts"].items():
            formatted_price = format_price(price, ticker)
            alert_list.append(f"• <code>{ticker}</code> → {formatted_price}")
        message = (
            "🔔 <b>Daftar Harga Target Aktif:</b>\n"
            + "\n".join(alert_list)
            + "\n\n"
            "📌 <b>Menu:</b>\n"
            "/setalert <code>TICKER</code> <code>HARGA</code> — Tambah target baru\n"
            "/delete_alert <code>TICKER</code> — Hapus target"
        )
    else:
        message = (
            "ℹ️ Anda belum menetapkan harga target apa pun.\n\n"
            "📌 <b>Menu:</b>\n"
            "/setalert <code>TICKER</code> <code>HARGA</code> — Tetapkan target harga"
        )
    update.message.reply_text(message, parse_mode='HTML')

def delete_alert(update, context):
    if not context.args:
        update.message.reply_text(
            "❌ Gunakan: /delete_alert <code>TICKER</code>\n"
            "Contoh: /delete_alert BBCA",
            parse_mode='HTML'
        )
        return

    ticker_input = context.args[0].upper()
    # Normalisasi ticker
    if ticker_input in [s.replace('.JK', '') for s in IHSG_STOCKS]:
        ticker = ticker_input + '.JK'
    elif ticker_input in SNP500_STOCKS:
        ticker = ticker_input
    elif ticker_input in [s.replace('-USD', '') for s in CRYPTO_SYMBOLS]:
        ticker = ticker_input + '-USD'
    else:
        ticker = ticker_input

    user_id = str(update.effective_user.id)
    if remove_price_alert(user_id, ticker):
        update.message.reply_text(
            f"✅ Harga target untuk <code>{ticker}</code> berhasil dihapus.",
            parse_mode='HTML'
        )
    else:
        update.message.reply_text(
            f"ℹ️ Tidak ada harga target untuk <code>{ticker}</code>.",
            parse_mode='HTML'
        )

# FUNGSI NOTIFIKASI OTOMATIS 
def send_alert_to_subscribers(ticker, signal_type, open_since, composite_score=None, prob_success=None, avg_pnl=None):
    """Kirim notifikasi ke SEMUA pengguna yang pernah /start (tanpa perlu berlangganan ticker)."""
    data = load_user_alerts()
    for user_id, info in data.items():
        chat_id = info["chat_id"]
        try:
            if signal_type == "BUY":
                message = (
                    f"🚨 <b>SNIPER RYAN ALERT — BUY</b> 🚨\n"
                    f"<b>Saham</b>: {ticker}\n"
                    f"<b>Open Sejak</b>: {open_since}\n"
                    f"<b>Skor Komposit</b>: {composite_score:.3f}\n"
                    f"<b>Probabilitas Profit ≥20%</b>: {prob_success:.2%}\n"
                    f"<b>Avg PnL Historis</b>: {avg_pnl:.2f}%"
                )
            else:  # SELL
                message = (
                    f"✅ <b>SNIPER RYAN ALERT — SELL</b> ✅\n"
                    f"<b>Saham</b>: {ticker}\n"
                    f"<b>Tutup pada</b>: {open_since}\n"
                    f"<b>PnL</b>: {avg_pnl:.2f}%\n"
                    f"<b>Hasil</b>: {'Untung' if avg_pnl > 0 else 'Rugi'}"
                )
            bot.send_message(chat_id=chat_id, text=message, parse_mode='HTML')
            save_sent_alert(ticker)  # Hindari duplikasi per ticker
            print(f"✅ Notifikasi terkirim ke {chat_id} untuk {ticker}")
        except Exception as e:
            print(f"❌ Gagal kirim ke {chat_id}: {e}")


def realtime_sell_scanner():
    """Scan setiap 10 menit untuk mendeteksi SELL baru."""
    sent_sells = set()  # Cache lokal untuk menghindari duplikasi dalam sesi ini
    
    while True:
        try:
            print(f"\n🔍 Pemindaian SELL real-time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            user_data = load_user_alerts()
            if not user_data:
                time.sleep(10 * 60)
                continue
            
            # Kumpulkan semua ticker yang diikuti pengguna
            all_tickers = set()
            for info in user_data.values():
                all_tickers.update(info["tickers"])
            
            if not all_tickers:
                time.sleep(10 * 60)
                continue
            
            today = datetime.today()
            start_date = today - pd.DateOffset(years=5)
            end_date = today
            
            for ticker in all_tickers:
                daily_data = fetch_daily_data(ticker, start_date, end_date)
                if daily_data is None:
                    continue
                
                signals = generate_signals_daily(daily_data, start_date, end_date)
                if signals.empty:
                    continue
                
                # Cek apakah ada SELL baru yang belum pernah dikirim
                sell_signals = signals[
                    (signals['Signal'] == 'SELL') & 
                    (signals['Hasil'] != 'Open')
                ]
                
                if sell_signals.empty:
                    continue
                
                latest_sell = sell_signals.iloc[-1]
                sell_key = f"{ticker}_{latest_sell['AlertDate']}"
                
                # Hindari duplikasi
                if sell_key in sent_sells:
                    continue
                
                # Cek apakah ini SELL benar-benar baru (dalam 24 jam terakhir)
                sell_date = pd.to_datetime(latest_sell['AlertDate'])
                if (datetime.now() - sell_date).days > 1:
                    sent_sells.add(sell_key)
                    continue
                
                # Kirim notifikasi SELL ke semua pengguna yang berlangganan
                for user_id, info in user_data.items():
                    if ticker in info["tickers"]:
                        chat_id = info["chat_id"]
                        message = (
                            f"✅ <b>SNIPER RYAN ALERT — SELL</b> ✅\n"
                            f"<b>Saham</b>: {ticker}\n"
                            f"<b>Tutup pada</b>: {latest_sell['AlertDate']}\n"
                            f"<b>PnL</b>: {latest_sell['PnL (%)']:.2f}%\n"
                            f"<b>Hasil</b>: {'Untung' if latest_sell['PnL (%)'] > 0 else 'Rugi'}"
                        )
                        try:
                            bot.send_message(chat_id=chat_id, text=message, parse_mode='HTML')
                            print(f"✅ Notifikasi SELL terkirim ke {chat_id} untuk {ticker}")
                            sent_sells.add(sell_key)
                        except Exception as e:
                            print(f"❌ Gagal kirim SELL ke {chat_id}: {e}")
            
            # Simpan cache ke file (opsional, untuk ketahanan restart)
            # Untuk kesederhanaan, kita gunakan cache lokal saja
            
        except Exception as e:
            print(f"❗ Error di realtime_sell_scanner: {e}")
        
        time.sleep(10 * 60)  # 10 menit
      
        
# === HANDLER UNTUK /alert_saham ===
def alert_saham(update, context):
    msg = (
        "📊 Pilih pasar untuk melihat sinyal BUY:\n"
        "/ihsg — Saham IHSG (Indonesia)\n"
        "/snp500 — Saham S&P 500 (AS)\n"
        "/crypto — Aset Kripto\n"
        "/cancel — Kembali ke menu utama"
    )
    update.message.reply_text(msg, parse_mode='HTML')
def ihsg(update, context):
    """Menangani pilihan pasar IHSG — tampilkan opsi Big/Small Cap."""
    msg = (
        "🇮🇩 <b>Pasar IHSG</b>\n"
        "Pilih jenis saham berdasarkan kapitalisasi:\n"
        "/big_cap — Saham Big-Cap dengan sinyal BUY\n"
        "/small_cap — Saham Small-Cap dengan sinyal BUY\n"
        "/cancel — Kembali ke menu utama"
    )
    update.message.reply_text(msg, parse_mode='HTML')
def snp500(update, context):
    user_id = str(update.effective_user.id)
    df = scan_and_rank_open_positions_by_market("SNP500")
    if df is None or df.empty:
        update.message.reply_text("❌ Tidak ada sinyal BUY di S&P 500 saat ini.")
        return
    _show_market_list(update, user_id, df, "SNP500")  # ✅ 4 argumen

def crypto(update, context):
    user_id = str(update.effective_user.id)
    df = scan_and_rank_open_positions_by_market("CRYPTO")
    if df is None or df.empty:
        update.message.reply_text("❌ Tidak ada sinyal BUY di pasar kripto saat ini.")
        return
    _show_market_list(update, user_id, df, "CRYPTO")  # ✅ 4 argumen

def _show_market_list(update, user_id, df, market):
    stock_list = df[['Ticker', 'Composite_Score', 'Open Since']].to_dict('records')
    save_user_session(user_id, {
        'mode': 'select_stock',
        'market': market,
        'stocks': stock_list,
        'page': 0,
        'per_page': 10
    })
    _send_stock_page(update, user_id)
    
def _show_cap_list(update, cap_type):
    user_id = str(update.effective_user.id)
    df = scan_and_rank_open_positions_by_market("IHSG")
    if df is None or df.empty:
        update.message.reply_text("❌ Tidak ada sinyal BUY saat ini.")
        return

    filtered = df[df['Cap Size'] == cap_type]
    if filtered.empty:
        update.message.reply_text(f"❌ Tidak ada saham {cap_type} dengan sinyal BUY.")
        return

    stock_list = filtered[['Ticker', 'Composite_Score', 'Open Since']].to_dict('records')
    save_user_session(user_id, {
        'mode': 'select_stock',
        'cap_type': cap_type,
        'stocks': stock_list,
        'page': 0,
        'per_page': 10
    })
    _send_stock_page(update, user_id)

def _send_stock_page(update, user_id):
    sessions = load_user_sessions()
    if user_id not in sessions or sessions[user_id].get('mode') != 'select_stock':
        return

    session = sessions[user_id]
    stocks = session['stocks']
    page = session.get('page', 0)
    per_page = session.get('per_page', 10)

    start_idx = page * per_page
    end_idx = start_idx + per_page
    current_page_stocks = stocks[start_idx:end_idx]

    if not current_page_stocks:
        update.message.reply_text("❌ Tidak ada saham lagi di halaman ini.")
        return

    # Bangun pesan
    # Gunakan 'cap_type' jika ada (untuk IHSG), jika tidak gunakan 'market'
    label = session.get('cap_type') or session.get('market', 'Saham')
    msg = f"📈 <b>{label} dengan Sinyal BUY:</b>\n"
    for i, s in enumerate(current_page_stocks, start_idx + 1):
        msg += f"{i}. {s['Ticker']} | Skor: {s['Composite_Score']:.3f} | Sejak: {s['Open Since']}\n"

    # Tambahkan menu navigasi berbasis perintah
    total_pages = (len(stocks) + per_page - 1) // per_page
    nav_buttons = []
    if page > 0:
        nav_buttons.append(f"/halaman_sebelumnya")
    if page < total_pages - 1:
        nav_buttons.append(f"/halaman_selanjutnya")

    if nav_buttons:
        msg += "\n\nNavigasi:\n" + " | ".join(nav_buttons)
    first_num = start_idx + 1
    last_num = min(end_idx, len(stocks))
    msg += f"\n\nKetik nomor ({first_num}-{last_num}) untuk lihat detail 20 tahun.\n"
    msg += "Atau kirim /cancel untuk kembali."

    try:
        update.message.reply_text(msg, parse_mode='HTML')
    except Exception as e:
        # Jika pesan masih terlalu panjang, potong saja
        if len(msg) > 4000:
            msg = msg[:3900] + "\n... (terlalu panjang, gunakan navigasi)"
            update.message.reply_text(msg, parse_mode='HTML')
        else:
            update.message.reply_text(f"❌ Terjadi kesalahan: {str(e)}")

def analyze(update, context):
    if not context.args:
        update.message.reply_text(
            "❌ Gunakan: /analyze <code>TICKER</code>\n"
            "Contoh:\n"
            "• IHSG: /analyze BBCA\n"
            "• SNP500: /analyze AAPL\n"
            "• Crypto: /analyze BTC",
            parse_mode='HTML'
        )
        return

    ticker_input = context.args[0].upper()
    
    # Normalisasi ticker
    if ticker_input in [s.replace('.JK', '') for s in IHSG_STOCKS]:
        ticker = ticker_input + '.JK'
    elif ticker_input in SNP500_STOCKS:
        ticker = ticker_input
    elif ticker_input in [s.replace('-USD', '') for s in CRYPTO_SYMBOLS]:
        ticker = ticker_input + '-USD'
    else:
        ticker = ticker_input

    if detect_market(ticker) is None:
        update.message.reply_text(
            f"❌ Simbol <code>{ticker_input}</code> tidak valid atau tidak didukung.\n"
            "Pastikan Anda memasukkan simbol yang benar untuk IHSG, S&P 500, atau Crypto.",
            parse_mode='HTML'
        )
        return

    # Lakukan analisis
    analysis = calculate_technical_analysis(ticker)
    if analysis is None:
        update.message.reply_text(
            f"❌ Gagal menganalisis {ticker}. Data tidak tersedia atau tidak mencukupi.",
            parse_mode='HTML'
        )
        return

    # Format pesan analisis
    curr_price = format_price(analysis['current_price'], ticker)
    msg = (
        f"📊 <b>{ticker} Market Analysis</b>\n\n"
        f"💰 Current Price: {curr_price}\n"
        f"🔄 Trend: <b>{analysis['trend']}</b>\n\n"
        f"📈 Technical Levels:\n"
        f"• EMA 13: {format_price(analysis['ema13'], ticker)} ({analysis['ema13_dev']:+.2f}%)\n"
        f"• EMA 21: {format_price(analysis['ema21'], ticker)} ({analysis['ema21_dev']:+.2f}%)\n"
        f"• Resistance: {format_price(analysis['resistance'], ticker)}\n"
        f"• Support: {format_price(analysis['support'], ticker)}\n\n"
        f"🔢 Fibonacci Analysis:\n"
        f"• 23.6% (TARGET): {format_price(analysis['fib_levels']['23.6%'], ticker)}\n"
        f"• 38.2% (Resistance): {format_price(analysis['fib_levels']['38.2%'], ticker)}\n"
        f"• 50.0% (Psychological): {format_price(analysis['fib_levels']['50.0%'], ticker)}\n"
        f"• 61.8% (Golden Support): {format_price(analysis['fib_levels']['61.8%'], ticker)}\n"
        f"• 78.6% (AREA BELI): {format_price(analysis['fib_levels']['78.6%'], ticker)}\n"
        f"• Position: {analysis['fib_position']}\n"
        f"• Zone: {analysis['fib_zone']}\n\n"
        f"📊 RSI Divergence Analysis:\n"
        f"• Current RSI: {analysis['rsi']:.1f}\n"
        f"• RSI Level: {analysis['rsi_status']}\n"
        f"• Divergence: {analysis['divergence']}\n\n"
        f"💡 Professional Trading Strategy:\n"
        f"• Action: {analysis['action']} ({analysis['confidence']} Confidence)\n"
    )
    
    if analysis['buy_zone']:
        msg += f"• Buy Zone: {analysis['buy_zone']}\n"
    if analysis['take_profit']:
        msg += f"• Take Profit: {analysis['take_profit']}\n"
    if analysis['stop_loss']:
        msg += f"• Stop Loss: {analysis['stop_loss']}\n"
    
    # Tambahkan navigasi
    msg += (
        f"\n📌 <b>Menu Analisis:</b>\n"
        f"/analyze <code>TICKER</code> — Analisis aset lain\n"
        f"/start — Kembali ke menu utama"
    )
    
    update.message.reply_text(msg, parse_mode='HTML')
         
def handle_navigation(update, context):
    user_id = str(update.effective_user.id)
    sessions = load_user_sessions()
    
    if user_id not in sessions or sessions[user_id].get('mode') != 'select_stock':
        return

    text = update.message.text.strip()
    session = sessions[user_id]

    if text == "< Prev":
        session['page'] = max(0, session['page'] - 1)
    elif text.startswith("Next"):
        total_pages = (len(session['stocks']) + session['per_page'] - 1) // session['per_page']
        session['page'] = min(total_pages - 1, session['page'] + 1)
    else:
        return

    save_user_session(user_id, session)
    _send_stock_page(update, user_id)
    
def big_cap(update, context):
    _show_cap_list(update, "Big-Cap")

def small_cap(update, context):
    _show_cap_list(update, "Small-Cap")

def cancel(update, context):
    user_id = str(update.effective_user.id)
    clear_user_session(user_id)
    update.message.reply_text("🔙 Kembali ke menu utama.\nKetik /start untuk melihat perintah.", parse_mode='HTML')

def handle_text(update, context):
    user_id = str(update.effective_user.id)
    sessions = load_user_sessions()
    
    if user_id not in sessions or sessions[user_id].get('mode') != 'select_stock':
        return

    try:
        choice = int(update.message.text.strip())
        stocks = sessions[user_id]['stocks']
        if 1 <= choice <= len(stocks):
            ticker = stocks[choice - 1]['Ticker']
            update.message.reply_text(f"📊 Memproses analisis 20 tahun untuk {ticker}...")
            
            # Dapatkan hasil analisis
            signals = process_single_stock_20years(ticker)
            if signals is None:
                update.message.reply_text("❌ Gagal memproses analisis.")
                clear_user_session(user_id)
                return
            # Pastikan signals adalah DataFrame
            if not isinstance(signals, pd.DataFrame) or signals.empty:
                update.message.reply_text("❌ Tidak ada sinyal yang ditemukan untuk saham ini.")
                clear_user_session(user_id)
                return
            
            # Buat pesan ringkasan
            buy_count = len(signals[signals['Signal'] == 'BUY'])
            sell_signals = signals[signals['Signal'] == 'SELL']
            sell_count = len(sell_signals)
            win_count = len(sell_signals[sell_signals['Hasil'] == 'Untung'])
            win_rate = (win_count / sell_count) * 100 if sell_count > 0 else 0
            avg_pnl = sell_signals['PnL (%)'].mean() if not sell_signals.empty else 0
            avg_duration = sell_signals['Durasi (Bulan)'].mean() if not sell_signals.empty else 0
            avg_runup = sell_signals['Run-up (%)'].mean() if not sell_signals.empty else 0
            avg_drawdown = sell_signals['Drawdown (%)'].mean() if not sell_signals.empty else 0
            
            # Format pesan ringkasan
            summary_msg = (
                f"📊 <b>RINGKASAN ANALISIS 20 TAHUN — {ticker}</b>\n"
                f"========================================\n"
                f"✅ Total BUY: {buy_count}\n"
                f"✅ Total SELL: {sell_count}\n"
                f"✅ Win Rate: {win_rate:.2f}% ({win_count} dari {sell_count} trade)\n"
                f"📈 Rata-rata PnL: {avg_pnl:.2f}%\n"
                f"⏱ Rata-rata Durasi: {avg_duration:.2f} bulan\n"
                f"🚀 Rata-rata Run-up: {avg_runup:.2f}%\n"
                f"🔻 Rata-rata Drawdown: {avg_drawdown:.2f}%\n"
                f"📊 Rasio Sharpe: {avg_pnl / (sell_signals['PnL (%)'].std(ddof=1) if not sell_signals.empty else 1):.3f}\n"
                f"💰 Faktor Profit: {sum(sell_signals[sell_signals['Hasil'] == 'Untung']['PnL (%)']) / abs(sum(sell_signals[sell_signals['Hasil'] == 'Rugi']['PnL (%)'])) if any(sell_signals[sell_signals['Hasil'] == 'Rugi']['PnL (%)']) else float('inf'):.2f}\n"
                f"⚠ Margin Call: 0\n"
                f"========================================\n"
                f"📋 Semua Sinyal (20 Tahun Terakhir):\n"
            )
            # Ambil 2 sinyal terakhir
            last_signals = signals.tail(2).copy()
            for _, row in last_signals.iterrows():
                open_val = int(row['Open']) if row['Open'] == int(row['Open']) else round(row['Open'], 2)
                close_val = int(row['Close']) if row['Close'] == int(row['Close']) else round(row['Close'], 2)
                price_val = int(row['Price']) if row['Price'] == int(row['Price']) else round(row['Price'], 2)
                durasi_val = row['Durasi (Bulan)'] if pd.notna(row['Durasi (Bulan)']) else ''
                runup_val = f"{row['Run-up (%)']:.2f}%" if pd.notna(row['Run-up (%)']) else '-'
                drawdown_val = f"{row['Drawdown (%)']:.2f}%" if pd.notna(row['Drawdown (%)']) else '-'

                if row['Signal'] == 'SELL':
                    summary_msg += (
                        f"• {row['AlertDate']} | {row['Signal']} | BasedOn: {row['BasedOnMonth']} | Open: {open_val} | Close: {close_val} | Price: {price_val} | PnL: {row['PnL (%)']}% | Hasil: {row['Hasil']} | Durasi: {durasi_val} bln | Run-up: {runup_val} | Drawdown: {drawdown_val}\n"
                    )
                else:
                    summary_msg += (
                        f"• {row['AlertDate']} | {row['Signal']} | BasedOn: {row['BasedOnMonth']} | Open: {open_val} | Close: {close_val} | Price: {price_val}\n"
                    )
            
            
            
            # Kirim ringkasan
            if len(summary_msg) > 4000:
                summary_msg = summary_msg[:3900] + "\n... (terlalu panjang, lihat file CSV)"
            try:
                update.message.reply_text(summary_msg, parse_mode='HTML')
            except Exception as e:
                print(f"⚠ Gagal kirim pesan ringkasan: {e}")
                update.message.reply_text("📊 Ringkasan statistik tidak bisa dikirim. Silakan coba lagi.")
            # Buat file CSV untuk history lengkap
            today_str = datetime.now().strftime("%Y%m%d")
            csv_filename = f"{ticker.replace('.JK', '')}_alert_history_{today_str}.csv"

            try:
                # Simpan ke file
                signals.to_csv(csv_filename, index=False)

                # Kirim file CSV ke user
                with open(csv_filename, 'rb') as f:
                    update.message.reply_document(document=f, caption=f"📎 History lengkap 20 tahun untuk {ticker}")
                # Hapus file setelah dikirim
                os.remove(csv_filename)
            except Exception as e:
                print(f"⚠ Gagal kirim file CSV: {e}")
                update.message.reply_text("📎 File CSV tidak bisa dikirim. Silakan coba lagi.")
                
            # Kirim menu akhir
            try:
                
                menu_msg = (
                    "📌 Menu Lanjutan:\n"
                    "/alert_saham — Kembali ke pemilihan Big/Small Cap\n"
                    "/exit — Kembali ke menu awal"
                )
                update.message.reply_text(menu_msg, parse_mode='HTML')
            
            except Exception as e:
                print(f"⚠ Gagal kirim menu: {e}")
                update.message.reply_text("/alert_saham — Kembali ke pemilihan Big/Small Cap\n/exit — Kembali ke menu awal")

            # Hapus sesi
            clear_user_session(user_id)
            
        else:
            update.message.reply_text(f"❌ Pilih nomor antara 1-{len(stocks)}.")
    except ValueError:
        update.message.reply_text("❌ Masukkan nomor valid.")
    except Exception as e:
        update.message.reply_text(f"❌ Terjadi kesalahan teknis: {str(e)}")
        print(f"❗ Error di handle_text: {e}")
def halaman_sebelumnya(update, context):
    user_id = str(update.effective_user.id)
    sessions = load_user_sessions()
    
    if user_id not in sessions or sessions[user_id].get('mode') != 'select_stock':
        update.message.reply_text("❌ Anda tidak dalam mode pemilihan saham.")
        return

    session = sessions[user_id]
    page = session.get('page', 0)
    if page > 0:
        session['page'] = page - 1
        save_user_session(user_id, session)
        _send_stock_page(update, user_id)
    else:
        update.message.reply_text("✅ Anda sudah di halaman pertama.")

def halaman_selanjutnya(update, context):
    user_id = str(update.effective_user.id)
    sessions = load_user_sessions()
    
    if user_id not in sessions or sessions[user_id].get('mode') != 'select_stock':
        update.message.reply_text("❌ Anda tidak dalam mode pemilihan saham.")
        return

    session = sessions[user_id]
    page = session.get('page', 0)
    per_page = session.get('per_page', 10)
    total_pages = (len(session['stocks']) + per_page - 1) // per_page

    if page < total_pages - 1:
        session['page'] = page + 1
        save_user_session(user_id, session)
        _send_stock_page(update, user_id)
    else:
        update.message.reply_text("✅ Anda sudah di halaman terakhir.")
         
def handle_text_or_navigation(update, context):
    text = update.message.text.strip()
    if text in ["< Prev", "Next >"]:
        handle_navigation(update, context)
    else:
        handle_text(update, context)
def exit_menu(update, context):
    user_id = str(update.effective_user.id)
    clear_user_session(user_id)
    start(update, context)
def portfolio_scanner():
    """Scan setiap 10 menit."""
    while True:
        try:
            check_portfolio_alarms()
        except Exception as e:
            print(f"❗ Error di portfolio scanner: {e}")
        time.sleep(10 * 60)  # 10 menit
def get_currency_symbol(ticker):
    market = detect_market(ticker)
    if market == 'IHSG':
        return 'Rp'
    else:
        return '$'

def format_price(price, ticker):
    currency = get_currency_symbol(ticker)
    if currency == 'Rp':
        return f"Rp {price:,.0f}"
    else:
        return f"${price:,.2f}"      
# === SETUP BOT ===
def setup_bot():
    
    updater = Updater(TELEGRAM_TOKEN, use_context=True)
    dp = updater.dispatcher
    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(CommandHandler("analyze", analyze))
    dp.add_handler(CommandHandler("alert_saham", alert_saham))
    dp.add_handler(CommandHandler("ihsg", ihsg))
    dp.add_handler(CommandHandler("snp500", snp500))
    dp.add_handler(CommandHandler("crypto", crypto))
    dp.add_handler(CommandHandler("setalert", setalert))
    dp.add_handler(CommandHandler("list_alert", list_alert))
    dp.add_handler(CommandHandler("delete_alert", delete_alert))
    dp.add_handler(CommandHandler("big_cap", big_cap))
    dp.add_handler(CommandHandler("small_cap", small_cap))
    dp.add_handler(CommandHandler("cancel", cancel))
    dp.add_handler(CommandHandler("exit", exit_menu))  
    dp.add_handler(MessageHandler(Filters.text & ~Filters.command, handle_text_or_navigation))
    dp.add_handler(CommandHandler("halaman_sebelumnya", halaman_sebelumnya))
    dp.add_handler(CommandHandler("halaman_selanjutnya", halaman_selanjutnya))
    dp.add_handler(CommandHandler("alarm_portfolio", alarm_portfolio))
    dp.add_handler(CommandHandler("editalarm_portfolio", editalarm_portfolio))
    dp.add_handler(CommandHandler("deletealarm_portfolio", deletealarm_portfolio))
    dp.add_handler(CommandHandler("listalarm_portfolio", listalarm_portfolio))
    dp.add_error_handler(error_handler)
    return updater


# === ERROR HANDLER ===
def error_handler(update, context):
    """Log error dan kirim pesan ke pengguna."""
    print(f"❗ Error: {context.error}")
    if update and update.effective_message:
        update.effective_message.reply_text("❌ Terjadi kesalahan. Silakan coba lagi.")


def keep_alive_ping(updater):
    """Ping server Telegram setiap 30 detik."""
    while True:
        try:
            updater.bot.get_me()
            print("🌐 Ping server Telegram berhasil.")
        except Exception as e:
            print(f"⚠ Ping gagal: {e}")
        time.sleep(30)

# bot.py
def send_realtime_sell_alerts():
    """Deteksi dan kirim notifikasi SELL untuk aset yang sebelumnya dalam posisi BUY."""
    try:
        # Muat posisi BUY terbuka dari cache bulan lalu (jika ada)
        previous_positions = set()
        for market in ["IHSG", "SNP500", "CRYPTO"]:
            cache_file = f"open_positions_cache_{market.lower()}.csv"
            if os.path.exists(cache_file):
                df = pd.read_csv(cache_file)
                previous_positions.update(df['Ticker'].tolist())
        
        if not previous_positions:
            print("ℹ️ Tidak ada posisi BUY sebelumnya untuk dipantau SELL.")
            return

        # Cek status terkini setiap ticker
        today = datetime.today()
        start_date = today - pd.DateOffset(years=5)
        end_date = today

        for ticker in previous_positions:
            try:
                daily_data = fetch_daily_data(ticker, start_date, end_date)
                if daily_data is None:
                    continue
                signals = generate_signals_daily(daily_data, start_date, end_date)
                if signals.empty:
                    continue

                last_signal = signals.iloc[-1]
                # Jika posisi BUY sebelumnya sekarang sudah SELL
                if last_signal['Signal'] == 'SELL' and last_signal['Hasil'] != 'Open':
                    # Kirim notifikasi ke SEMUA user aktif
                    user_data = load_user_alerts()
                    for user_id, info in user_data.items():
                        chat_id = info["chat_id"]
                        message = (
                            f"✅ <b>SNIPER RYAN ALERT — SELL</b> ✅\n"
                            f"<b>Saham</b>: {ticker}\n"
                            f"<b>Tutup pada</b>: {last_signal['AlertDate']}\n"
                            f"<b>PnL</b>: {last_signal['PnL (%)']:.2f}%\n"
                            f"<b>Hasil</b>: {'Untung' if last_signal['PnL (%)'] > 0 else 'Rugi'}"
                        )
                        try:
                            bot.send_message(chat_id=chat_id, text=message, parse_mode='HTML')
                            print(f"✅ Notifikasi SELL dikirim untuk {ticker} ke {chat_id}")
                        except Exception as e:
                            print(f"❌ Gagal kirim SELL ke {chat_id}: {e}")
            except Exception as e:
                print(f"⚠️ Error proses SELL untuk {ticker}: {e}")
                continue

    except Exception as e:
        print(f"❗ Error umum di send_realtime_sell_alerts: {e}")
        
def monthly_buy_scanner():
    """
    Pindai posisi BUY terbuka setiap tanggal 25 jam 23:55 WIB.
    - Kirim notifikasi SELL untuk aset yang keluar dari posisi BUY.
    - Kirim notifikasi BUY untuk aset yang baru masuk posisi BUY.
    """
    while True:
        now = datetime.now()
        if now.day == 25 and now.hour == 23 and now.minute >= 55:
            try:
                print(f"\n📆 Pembaruan bulanan dimulai: {now.strftime('%Y-%m-%d %H:%M:%S')} (WIB)")
                markets = ["IHSG", "SNP500", "CRYPTO"]
                
                # === LANGKAH 1: Muat posisi BUY sebelumnya dari cache ===
                previous_buy_positions = set()
                for market in markets:
                    cache_file = f"open_positions_cache_{market.lower()}.csv"
                    if os.path.exists(cache_file):
                        try:
                            df_prev = pd.read_csv(cache_file)
                            if 'Ticker' in df_prev.columns:
                                previous_buy_positions.update(df_prev['Ticker'].tolist())
                        except Exception as e:
                            print(f"⚠️ Gagal baca cache lama untuk {market}: {e}")

                # === LANGKAH 2: Pemindaian ulang semua market ===
                current_buy_positions = set()
                for market in markets:
                    df = scan_and_rank_open_positions_by_market(market)
                    if df is not None and not df.empty and 'Ticker' in df.columns:
                        current_buy_positions.update(df['Ticker'].tolist())
                        print(f"  → {len(df)} saham/aset BUY terbuka untuk {market}.")
                    else:
                        print(f"  → Tidak ada posisi BUY terbuka untuk {market}.")

                # === LANGKAH 3: Deteksi dan kirim notifikasi SELL ===
                sold_positions = previous_buy_positions - current_buy_positions
                if sold_positions:
                    print(f"  🔍 Mendeteksi {len(sold_positions)} aset yang sudah SELL:")
                    today = datetime.today()
                    start_date = today - pd.DateOffset(years=5)
                    end_date = today

                    for ticker in sold_positions:
                        try:
                            daily_data = fetch_daily_data(ticker, start_date, end_date)
                            if daily_data is None:
                                continue
                            signals = generate_signals_daily(daily_data, start_date, end_date)
                            if signals.empty:
                                continue

                            sell_signals = signals[
                                (signals['Signal'] == 'SELL') & (signals['Hasil'] != 'Open')
                            ]
                            if sell_signals.empty:
                                continue
                            latest_sell = sell_signals.iloc[-1]

                            user_data = load_user_alerts()
                            for user_id, info in user_data.items():
                                chat_id = info["chat_id"]
                                message = (
                                    f"✅ <b>SNIPER RYAN ALERT — SELL</b> ✅\n"
                                    f"<b>Saham</b>: {ticker}\n"
                                    f"<b>Tutup pada</b>: {latest_sell['AlertDate']}\n"
                                    f"<b>PnL</b>: {latest_sell['PnL (%)']:.2f}%\n"
                                    f"<b>Hasil</b>: {'Untung' if latest_sell['PnL (%)'] > 0 else 'Rugi'}"
                                )
                                try:
                                    bot.send_message(chat_id=chat_id, text=message, parse_mode='HTML')
                                    print(f"    ✅ Notifikasi SELL dikirim untuk {ticker} ke {chat_id}")
                                except Exception as e:
                                    print(f"    ❌ Gagal kirim SELL ke {chat_id}: {e}")
                        except Exception as e:
                            print(f"    ⚠️ Error proses SELL untuk {ticker}: {e}")
                else:
                    print("  ➖ Tidak ada aset yang keluar dari posisi BUY.")

                # === LANGKAH 4: Deteksi dan kirim notifikasi BUY untuk posisi baru ===
                new_buy_positions = current_buy_positions - previous_buy_positions
                if new_buy_positions:
                    print(f"  🔍 Mendeteksi {len(new_buy_positions)} aset baru yang masuk posisi BUY:")
                    today = datetime.today()
                    start_date = today - pd.DateOffset(years=5)
                    end_date = today

                    for ticker in new_buy_positions:
                        try:
                            daily_data = fetch_daily_data(ticker, start_date, end_date)
                            if daily_data is None:
                                continue
                            signals = generate_signals_daily(daily_data, start_date, end_date)
                            if signals.empty:
                                continue

                            last_signal = signals.iloc[-1]
                            if not (last_signal['Signal'] == 'BUY' or 
                                   (last_signal['Signal'] == 'SELL' and last_signal['Hasil'] == 'Open')):
                                continue

                            # Hitung skor hanya dari SELL yang selesai
                            sell_signals = signals[
                                (signals['Signal'] == 'SELL') & (signals['Hasil'] != 'Open')
                            ]
                            if sell_signals.empty:
                                score_info = {
                                    'Composite_Score': 0.0,
                                    'Prob_Success': 0.0,
                                    'Avg_PnL': 0.0
                                }
                            else:
                                score_info = calculate_profit_probability_score(sell_signals)

                            # Kirim ke SEMUA user aktif
                            user_data = load_user_alerts()
                            for user_id, info in user_data.items():
                                chat_id = info["chat_id"]
                                open_since = last_signal['AlertDate']
                                message = (
                                    f"🚨 <b>SNIPER RYAN ALERT — BUY</b> 🚨\n"
                                    f"<b>Saham</b>: {ticker}\n"
                                    f"<b>Open Sejak</b>: {open_since}\n"
                                    f"<b>Skor Komposit</b>: {score_info['Composite_Score']:.3f}\n"
                                    f"<b>Probabilitas Profit ≥20%</b>: {score_info['Prob_Success']:.2%}\n"
                                    f"<b>Avg PnL Historis</b>: {score_info['Avg_PnL']:.2f}%"
                                )
                                try:
                                    bot.send_message(chat_id=chat_id, text=message, parse_mode='HTML')
                                    print(f"    ✅ Notifikasi BUY dikirim untuk {ticker} ke {chat_id}")
                                except Exception as e:
                                    print(f"    ❌ Gagal kirim BUY ke {chat_id}: {e}")
                        except Exception as e:
                            print(f"    ⚠️ Error proses BUY untuk {ticker}: {e}")
                else:
                    print("  ➖ Tidak ada aset baru yang masuk posisi BUY.")

                print("✅ Pembaruan bulanan selesai.")
                time.sleep(3900)  # Tunggu 65 menit

            except Exception as e:
                print(f"❗ Error kritis di monthly_buy_scanner: {e}")
                time.sleep(60)
        else:
            time.sleep(60)  # Cek setiap menit
    
if __name__ == "__main__":
    print("🚀 Bot berjalan dalam mode polling (lokal).")
    print("💬 Buka Telegram dan kirim /start ke bot Anda.")
    
    # 1. Inisialisasi updater TERLEBIH DAHULU
    updater = setup_bot()
    
    # 2. Jalankan semua thread background
    sell_scanner_thread = threading.Thread(target=realtime_sell_scanner, daemon=True)
    sell_scanner_thread.start()
    
    portfolio_thread = threading.Thread(target=portfolio_scanner, daemon=True)
    portfolio_thread.start()
    
    price_alert_thread = threading.Thread(target=price_alert_scanner, daemon=True)
    price_alert_thread.start()
    
    monthly_thread = threading.Thread(target=monthly_buy_scanner, daemon=True)
    monthly_thread.start()
    
    # Jalankan pemindaian Bullish Retest (10 menit)
    bullish_thread = threading.Thread(target=bullish_retest_scanner, daemon=True)
    bullish_thread.start()
    ping_thread = threading.Thread(target=keep_alive_ping, args=(updater,), daemon=True)
    ping_thread.start()
    
    # 4. Mulai polling
    updater.start_polling()
    updater.idle()