import yfinance as yf
import pandas as pd
import streamlit as st
import plotly.graph_objs as go
from ta.momentum import RSIIndicator

st.set_page_config(layout="wide", page_title="Stock Analyzer Pro")

# ----------- UTILITY FUNCTIONS -----------
def fetch_stock_data(ticker, period="60d", interval="1d"):
    stock = yf.Ticker(ticker)
    data = stock.history(period=period, interval=interval)
    data.reset_index(inplace=True)
    return data

def analyze_stock(data, sma_short=5, sma_long=20):
    data['SMA_short'] = data['Close'].rolling(window=sma_short).mean()
    data['SMA_long'] = data['Close'].rolling(window=sma_long).mean()
    data['RSI'] = RSIIndicator(close=data['Close'], window=14).rsi()

    data['Signal'] = None
    for i in range(1, len(data)):
        if data['SMA_short'].iloc[i-1] <= data['SMA_long'].iloc[i-1] and data['SMA_short'].iloc[i] > data['SMA_long'].iloc[i]:
            data.at[i, 'Signal'] = 'Buy'
        elif data['SMA_short'].iloc[i-1] >= data['SMA_long'].iloc[i-1] and data['SMA_short'].iloc[i] < data['SMA_long'].iloc[i]:
            data.at[i, 'Signal'] = 'Sell'
    return data

def plot_candlestick(data):
    fig = go.Figure()
    fig.add_trace(go.Candlestick(
        x=data['Date'],
        open=data['Open'], high=data['High'], low=data['Low'], close=data['Close'],
        name='Candlestick'))
    fig.add_trace(go.Scatter(x=data['Date'], y=data['SMA_short'], line=dict(color='orange'), name='SMA Short'))
    fig.add_trace(go.Scatter(x=data['Date'], y=data['SMA_long'], line=dict(color='blue'), name='SMA Long'))

    buy_signals = data[data['Signal'] == 'Buy']
    sell_signals = data[data['Signal'] == 'Sell']
    fig.add_trace(go.Scatter(x=buy_signals['Date'], y=buy_signals['Close'], mode='markers', marker=dict(color='green', size=10), name='Buy'))
    fig.add_trace(go.Scatter(x=sell_signals['Date'], y=sell_signals['Close'], mode='markers', marker=dict(color='red', size=10), name='Sell'))

    fig.update_layout(title='Candlestick with Buy/Sell Signals', xaxis_rangeslider_visible=False)
    return fig

def backtest_strategy(data):
    balance = 100000  # initial capital
    position = 0
    entry_price = 0
    trades = []

    for index, row in data.iterrows():
        if row['Signal'] == 'Buy' and position == 0:
            position = balance // row['Close']
            entry_price = row['Close']
            balance -= position * entry_price
            trades.append((row['Date'], 'Buy', row['Close']))
        elif row['Signal'] == 'Sell' and position > 0:
            balance += position * row['Close']
            trades.append((row['Date'], 'Sell', row['Close']))
            position = 0

    if position > 0:
        balance += position * data['Close'].iloc[-1]

    return balance, trades

# ----------- STREAMLIT UI -----------
st.title("📈 Stock Analyzer Pro")

symbol = st.text_input("Enter NSE/BSE Symbol (e.g., RELIANCE.NS)", value="RELIANCE.NS")
budget = st.number_input("Investment Budget (₹)", value=5000)
sma_short = st.slider("Short-term SMA Window", 3, 20, 5)
sma_long = st.slider("Long-term SMA Window", 10, 50, 20)

if symbol:
    data = fetch_stock_data(symbol)
    data = analyze_stock(data, sma_short, sma_long)
    
    latest_price = data['Close'].iloc[-1]
    affordable_shares = int(budget // latest_price)
    signal = data['Signal'].dropna().iloc[-1] if data['Signal'].dropna().any() else "Hold"

    col1, col2, col3 = st.columns(3)
    col1.metric("Current Price", f"₹{latest_price:.2f}")
    col2.metric("Latest Signal", signal)
    col3.metric("Affordable Shares", affordable_shares)

    tab1, tab2 = st.tabs(["📊 Chart View", "🔁 Backtest"])

    with tab1:
        st.plotly_chart(plot_candlestick(data), use_container_width=True)

    with tab2:
        final_balance, trades = backtest_strategy(data)
        st.subheader(f"Final Capital: ₹{final_balance:.2f}")
        st.text("Trade Log:")
        for date, action, price in trades:
            st.write(f"{action} @ ₹{price:.2f} on {date.strftime('%Y-%m-%d')}")