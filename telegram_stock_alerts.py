import logging
import os
import yfinance as yf
import pandas as pd
import requests
import mplfinance as mpf
import matplotlib.pyplot as plt
from ta.momentum import RSIIndicator
from datetime import datetime
from pytz import timezone
from apscheduler.schedulers.blocking import BlockingScheduler
import matplotlib.gridspec as gridspec
import nltk
from textblob import TextBlob
from bs4 import BeautifulSoup

nltk.download('punkt')  # For sentiment analysis

# ------------------ LOGGING SETUP ------------------
os.makedirs("logs", exist_ok=True)
log_filename = f"logs/stock_alert_log_{datetime.now().strftime('%Y-%m-%d')}.txt"

logger = logging.getLogger()
logger.setLevel(logging.INFO)

formatter = logging.Formatter('%(asctime)s [%(levelname)s] %(message)s', "%H:%M:%S")

file_handler = logging.FileHandler(log_filename)
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)

# ------------------ CONFIG ------------------
TELEGRAM_BOT_TOKEN = "7821248580:AAHwVfpU4yJf6lUEOl6VsjMpL4xF4SLlfoQ"
TELEGRAM_USER_IDS = [
    -4763124777
]

STOCK_WATCHLISTS = {
    "Tech Giants": ["TCS.NS", "INFY.NS", "WIPRO.NS"],
    "Energy": ["RELIANCE.NS", "ONGC.NS", "NTPC.NS", "RELIANCEPWR.NS"],
    "Finance": ["HDFCBANK.NS", "ICICIBANK.NS", "SBIN.NS", "BAJAJHLDNG.NS"],
    "Automobile": ["TATAMOTORS.NS", "OLA.NS"],
    "Infrastructure": ["RVNL.NS"],
    "Consumer Tech": ["ZOMATO.NS"],
    "Pharma": ["SUNPHARMA.NS", "CIPLA.NS"],
    "Retail": ["DMART.NS"]
}

INDEX_TICKERS = {
    "NIFTY 50": "^NSEI",
    "BANK NIFTY": "^NSEBANK"
}

SMA_SHORT = 5
SMA_LONG = 20
RSI_THRESHOLD = 30

# NSE/BSE Holidays (partial list)
nse_holidays = {
    "2025-01-26", "2025-03-29", "2025-04-14", "2025-05-01",
    "2025-08-15", "2025-10-02", "2025-10-24", "2025-11-12", "2025-12-25"
}
nse_holidays = set(pd.to_datetime(list(nse_holidays)).date)

def is_trading_day(date=None):
    ist = timezone("Asia/Kolkata")
    date = date or datetime.now(ist).date()
    return date.weekday() < 5 and date not in nse_holidays

# ------------------ TELEGRAM ALERTS ------------------
def send_telegram_alert(message):
    for chat_id in TELEGRAM_USER_IDS:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = {
            "chat_id": chat_id,
            "text": message,
            "parse_mode": "Markdown"
        }
        try:
            response = requests.post(url, json=payload)
            if response.status_code != 200:
                print(f"❌ Error sending to {chat_id}: {response.status_code}, {response.json()}")
            else:
                print(f"✅ Alert sent to {chat_id}")
        except Exception as e:
            print(f"❌ Exception sending to {chat_id}: {e}")

def send_telegram_image(image_path, caption=""):
    for chat_id in TELEGRAM_USER_IDS:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendPhoto"
        with open(image_path, "rb") as image_file:
            files = {"photo": image_file}
            data = {
                "chat_id": chat_id,
                "caption": caption,
                "parse_mode": "Markdown"
            }
            try:
                response = requests.post(url, data=data, files=files)
                if response.status_code != 200:
                    print(f"❌ Error sending image to {chat_id}: {response.status_code}, {response.json()}")
                else:
                    print(f"✅ Image sent to {chat_id}")
            except Exception as e:
                print(f"❌ Failed to send image to {chat_id}: {e}")

# ------------------ ANALYSIS ------------------
def fetch_stock_data(ticker):
    try:
        stock = yf.Ticker(ticker)
        data = stock.history(period="15d", interval="1h")
        data.reset_index(inplace=True)
        return data
    except:
        return pd.DataFrame()

def analyze_signals(data):
    data['SMA_short'] = data['Close'].rolling(window=SMA_SHORT).mean()
    data['SMA_long'] = data['Close'].rolling(window=SMA_LONG).mean()
    data['RSI'] = RSIIndicator(close=data['Close'], window=14).rsi()

    signal = "Hold"
    if len(data) >= SMA_LONG:
        if data['SMA_short'].iloc[-1] > data['SMA_long'].iloc[-1] and data['RSI'].iloc[-1] > RSI_THRESHOLD:
            signal = "Buy"
        elif data['SMA_short'].iloc[-1] < data['SMA_long'].iloc[-1]:
            signal = "Sell"
    return signal, data['Close'].iloc[-1]

def plot_stock_chart(df, ticker):
    df = df.copy()
    df['Datetime'] = pd.to_datetime(df['Datetime'])
    df.set_index('Datetime', inplace=True)
    df['SMA_short'] = df['Close'].rolling(window=SMA_SHORT).mean()
    df['SMA_long'] = df['Close'].rolling(window=SMA_LONG).mean()
    df['RSI'] = RSIIndicator(close=df['Close'], window=14).rsi()

    filename = f"{ticker.replace('.NS', '')}_combined_chart.png"
    filepath = os.path.join("charts", filename)
    os.makedirs("charts", exist_ok=True)

    fig = plt.figure(figsize=(10, 8))
    spec = gridspec.GridSpec(nrows=2, ncols=1, height_ratios=[3, 1])

    ax1 = fig.add_subplot(spec[0])
    mpf.plot(
        df,
        type='candle',
        mav=(SMA_SHORT, SMA_LONG),
        ax=ax1,
        axtitle=f"{ticker} - Price & SMA",
        volume=False,
        style='charles',
        show_nontrading=True
    )

    ax2 = fig.add_subplot(spec[1], sharex=ax1)
    ax2.plot(df.index, df['RSI'], label='RSI', color='purple')
    ax2.axhline(y=70, color='red', linestyle='--', label='Overbought (70)')
    ax2.axhline(y=30, color='green', linestyle='--', label='Oversold (30)')
    ax2.set_ylabel("RSI")
    ax2.set_ylim(0, 100)
    ax2.legend()
    ax2.grid(True)

    plt.tight_layout()
    plt.savefig(filepath)
    plt.close()

    return filepath

# ------------------ INDEX ALERTS ------------------
def check_index_alerts():
    ist = timezone("Asia/Kolkata")
    now = datetime.now(ist)

    for name, ticker in INDEX_TICKERS.items():
        df = fetch_stock_data(ticker)
        if df.empty:
            print(f"⚠️ No data for {name}")
            continue

        signal, price = analyze_signals(df)
        icon = "✅" if signal == "Buy" else "❌" if signal == "Sell" else "⏸️"

        if signal in ["Buy", "Sell"]:
            df.index.name = "Datetime"
            chart_path = plot_stock_chart(df, ticker)
            msg = f"*{signal} Signal* on *{name}*\nIndex Level: ₹{price:.2f}\nTime: {now.strftime('%Y-%m-%d %H:%M')}"
            send_telegram_alert(msg)
            send_telegram_image(chart_path, f"{name} Chart")
            
# ------------------ NEWS-BASED PREDICTIONS ------------------
def get_news_headlines(stock_name, max_headlines=5):
    query = stock_name + " stock"
    url = f"https://news.google.com/search?q={query}&hl=en-IN&gl=IN&ceid=IN:en"
    try:
        response = requests.get(url, timeout=5)
        soup = BeautifulSoup(response.content, "html.parser")
        headlines = [a.get_text() for a in soup.find_all("a", class_="DY5T1d", limit=max_headlines)]
        return headlines
    except Exception as e:
        print(f"❌ Failed to fetch headlines for {stock_name}: {e}")
        return []

def analyze_sentiment(texts):
    polarity_sum = sum(TextBlob(text).sentiment.polarity for text in texts)
    avg_polarity = polarity_sum / len(texts) if texts else 0
    if avg_polarity > 0.1:
        return "Positive"
    elif avg_polarity < -0.1:
        return "Negative"
    else:
        return "Neutral"

def smart_predict_stock_sentiment(ticker):
    stock_name = ticker.replace(".NS", "").replace(".BSE", "")
    headlines = get_news_headlines(stock_name)
    sentiment = analyze_sentiment(headlines)
    prediction = {
        "Positive": "📈 *Buy Opportunity* expected in upcoming days.",
        "Negative": "📉 *Sell or Avoid* — possible drop expected.",
        "Neutral": "⏸️ *Hold* — no major move expected."
    }[sentiment]
    return sentiment, prediction

def send_prediction_alert():
    ist = timezone("Asia/Kolkata")
    now = datetime.now(ist)
    message_lines = [f"🔮 *Upcoming Stock Forecast* — {now.strftime('%Y-%m-%d')}\n"]
    for category, stocks in STOCK_WATCHLISTS.items():
        message_lines.append(f"📂 *{category}*")
        for ticker in stocks:
            sentiment, prediction = smart_predict_stock_sentiment(ticker)
            message_lines.append(f"🔹 {ticker}: {prediction}")
    full_message = "\n".join(message_lines)
    send_telegram_alert(full_message)

# ------------------ MAIN ALERT SYSTEM ------------------
def run_alert_system():
    ist = timezone('Asia/Kolkata')
    now = datetime.now(ist)

    if not is_trading_day(now.date()):
        print("📛 Market holiday or weekend. No alerts.")
        return

    market_close_time = now.replace(hour=15, minute=30, second=0, microsecond=0)
    if now > market_close_time:
        print("🕞 Market closed. No alerts after 3:30 PM IST.")
        return

    print(f"Checking stocks at {now.strftime('%Y-%m-%d %H:%M:%S')}...")
    summary_lines = []

    for category, stock_list in STOCK_WATCHLISTS.items():
        summary_lines.append(f"📂 *{category}*")

        for stock in stock_list:
            data = fetch_stock_data(stock)
            if data.empty:
                print(f"⚠️ Skipping {stock} (no data)")
                continue

            signal, price = analyze_signals(data)
            icon = "✅" if signal == "Buy" else "❌" if signal == "Sell" else "⏸️"
            line = f"{icon} {signal}: {stock} @ ₹{price:.2f}"
            print(line)
            summary_lines.append(line)

            if signal in ["Buy", "Sell"]:
                data.index.name = "Datetime"
                chart_path = plot_stock_chart(data, stock)

                message = f"*{signal} Signal* for *{stock}*\nPrice: ₹{price:.2f}\nTime: {now.strftime('%Y-%m-%d %H:%M')}"
                send_telegram_alert(message)
                send_telegram_image(chart_path, f"{stock} Chart")
                
    check_index_alerts()

    if summary_lines:
        summary_msg = f"📊 *Stock Signal Summary* ({now.strftime('%Y-%m-%d')})\n\n"
        summary_msg += "\n".join(summary_lines)
        send_telegram_alert(summary_msg)

# ------------------ MORNING GREETING ------------------
def send_market_open_greeting():
    ist = timezone("Asia/Kolkata")
    now = datetime.now(ist)
    date_str = now.strftime('%Y-%m-%d')
    
    is_open = is_trading_day(now.date())
    topic = "Indian stock market"
    headlines = get_news_headlines(topic, max_headlines=3)
    
    news_block = "\n".join([f"{i+1}. 📌 {headline}" for i, headline in enumerate(headlines)])
    
    if is_open:
        greeting = (
            f"🌞 *Good Morning, Investors!*\n"
            f"📈 The Indian stock market is *OPEN* today!\n"
            f"🕘 Time: {now.strftime('%H:%M')} IST\n"
            f"💡 Tip of the Day: _Patience pays. Trade with discipline._\n\n"
            f"📰 *Top Market News:*\n{news_block}\n\n"
            f"📊 Stay tuned for live alerts during market hours!\n"
            f"💹 Wishing you a profitable day!"
        )
    else:
        greeting = (
            f"🌞 *Good Morning!*\n"
            f"📛 The Indian stock market is *CLOSED* today.\n"
            f"🗓️ Date: {date_str}\n\n"
            f"📰 *Market News & Highlights:*\n{news_block}\n\n"
            f"💬 Use today to learn, plan, and relax. 📚"
        )
    
    send_telegram_alert(greeting)

# ------------------ SCHEDULER ------------------
if __name__ == "__main__":
    scheduler = BlockingScheduler(timezone='Asia/Kolkata')
    scheduler.add_job(send_market_open_greeting, 'cron', day_of_week='mon-fri', hour=9, minute=15)
    scheduler.add_job(run_alert_system, 'cron', day_of_week='mon-fri', hour='9-15', minute=30)
    scheduler.add_job(send_prediction_alert, 'cron', day_of_week='mon-fri', hour=16, minute=0)

    print("🚀 Stock alert system started with APScheduler.")
    scheduler.start()
