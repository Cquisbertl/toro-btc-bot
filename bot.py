import os
import asyncio
import requests
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

CHATS = set()

def get_klines():
    url = "https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=1h&limit=100"
    data = requests.get(url, timeout=10).json()
    return [float(c[4]) for c in data]

def get_precio():
    url = "https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT"
    return float(requests.get(url, timeout=10).json()["price"])

def calc_rsi(closes, period=14):
    gains, losses = [], []
    for i in range(1, len(closes)):
        diff = closes[i] - closes[i-1]
        gains.append(max(diff, 0))
        losses.append(max(-diff, 0))
    avg_gain = sum(gains[-period:]) / period
    avg_loss = sum(losses[-period:]) / period
    if avg_loss == 0:
        return 100
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def calc_ema(closes, period):
    k = 2 / (period + 1)
    ema = closes[0]
    for price in closes[1:]:
        ema = price * k + ema * (1 - k)
    return ema

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    CHATS.add(update.effective_chat.id)
    await update.message.reply_text("¡Listo! 🐂 Toro BTC activado.\n\nTe aviso cada 1 hora si hay señal de compra o venta.\nUsa /precio para ver el precio ahora.")

async def precio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        p = get_precio()
        await update.message.reply_text(f"BTC/USDT ahora: ${p:,.2f}")
    except:
        await update.message.reply_text("No pude traer el precio, intenta de nuevo.")

async def revisar_senales(context: ContextTypes.DEFAULT_TYPE):
    if not CHATS:
        return
    try:
        closes = get_klines()
        precio_actual = closes[-1]
        rsi = calc_rsi(closes)
        ema50 = calc_ema(closes, 50)
        mensaje = None
        if rsi < 30 and precio_actual > ema50:
            mensaje = f"🟢 SEÑAL COMPRA BTC/USDT\nPrecio: ${precio_actual:,.2f}\nRSI: {rsi:.1f}\nTendencia: Alcista"
        elif rsi > 70 and precio_actual < ema50:
            mensaje = f"🔴 SEÑAL VENTA BTC/USDT\nPrecio: ${precio_actual:,.2f}\nRSI: {rsi:.1f}\nTendencia: Bajista"
        if mensaje:
            for chat_id in CHATS:
                await context.bot.send_message(chat_id=chat_id, text=mensaje)
    except Exception as e:
        print("Error:", e)

async def main():
    token = os.environ.get("TOKEN")
    app = ApplicationBuilder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("precio", precio))
    app.job_queue.run_repeating(revisar_senales, interval=3600, first=10)
    await app.run_polling()

if __name__ == "__main__":
    asyncio.run(main())
