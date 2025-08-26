# AI Intraday Trading Bot - FREE Starter Template (Paper Trading)
# Data Source: Yahoo Finance (via yfinance) - Delayed Data
# Strategy: Predict if price will go UP/DOWN next interval using ML, simulate trades

import yfinance as yf
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
import datetime
import time

# === CONFIGURATION ===
STOCK = "RELIANCE.NS"  # NSE stock symbol
INTERVAL = "5m"         # 5-minute candles
PERIOD = "1d"           # Past 1 day data

# === FETCH DATA ===
def get_intraday_data(stock, interval, period):
    data = yf.download(tickers=stock, interval=interval, period=period)
    data.dropna(inplace=True)
    return data

# === PREPARE DATA ===
def prepare_data(data):
    data = data.copy()
    data['Return'] = data['Close'].pct_change()
    data['Target'] = (data['Return'].shift(-1) > 0).astype(int)
    data.dropna(inplace=True)
    features = ['Open', 'High', 'Low', 'Close', 'Volume']
    return data[features], data['Target'], data

# === TRAIN MODEL ===
def train_model(X, y):
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, shuffle=False)
    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)
    accuracy = accuracy_score(y_test, model.predict(X_test))
    print(f"Model Accuracy: {accuracy:.2f}")
    return model

# === SIMULATE TRADE ===
def simulate_trade(model, data):
    latest = data[-1:]
    prediction = model.predict(latest[['Open', 'High', 'Low', 'Close', 'Volume']])[0]
    price = float(data['Close'].iloc[-1])  # <- Fix here
    direction = "BUY" if prediction == 1 else "SELL"
    print(f"[Signal] {direction} at {price:.2f} | Time: {data.index[-1]}")


# === MAIN LOOP ===
print(f"\n--- AI Intraday Bot (Paper Trading) for {STOCK} ---")
data = get_intraday_data(STOCK, INTERVAL, PERIOD)
X, y, processed_data = prepare_data(data)
model = train_model(X, y)
simulate_trade(model, processed_data)

# Optional: Repeat every 5 mins (for real-time simulation)
# while True:
#     data = get_intraday_data(STOCK, INTERVAL, PERIOD)
#     X, y, processed_data = prepare_data(data)
#     model = train_model(X, y)
#     simulate_trade(model, processed_data)
#     time.sleep(300)  # Wait 5 mins
