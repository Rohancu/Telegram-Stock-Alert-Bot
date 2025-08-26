import yfinance as yf
import pandas as pd
from datetime import datetime
from ta.momentum import RSIIndicator

def fetch_stock_data(ticker, period="5d", interval="15m"):
    """
    Fetch stock data for the given ticker.
    """
    stock = yf.Ticker(ticker)
    data = stock.history(period=period, interval=interval)
    return data

def analyze_stock(data):
    """
    Analyze the stock using SMA crossover and RSI indicator.
    Returns suggestion and trend score.
    """
    data['SMA_5'] = data['Close'].rolling(window=5).mean()
    data['SMA_20'] = data['Close'].rolling(window=20).mean()
    
    # Add RSI
    rsi = RSIIndicator(close=data['Close'], window=14)
    data['RSI'] = rsi.rsi()

    # Ensure we have enough data
    if len(data) < 21 or data['SMA_5'].isna().any() or data['SMA_20'].isna().any():
        return "Hold", "Insufficient Data"

    sma_signal = "Hold"
    if data['SMA_5'].iloc[-2] <= data['SMA_20'].iloc[-2] and data['SMA_5'].iloc[-1] > data['SMA_20'].iloc[-1]:
        sma_signal = "Buy"
    elif data['SMA_5'].iloc[-2] >= data['SMA_20'].iloc[-2] and data['SMA_5'].iloc[-1] < data['SMA_20'].iloc[-1]:
        sma_signal = "Sell"

    rsi_value = data['RSI'].iloc[-1]
    if rsi_value < 30:
        rsi_signal = "Oversold"
    elif rsi_value > 70:
        rsi_signal = "Overbought"
    else:
        rsi_signal = "Neutral"

    # Combine both signals into a trend score
    if sma_signal == "Buy" and rsi_signal == "Oversold":
        score = "🔥 Strong Buy"
    elif sma_signal == "Buy" and rsi_signal == "Neutral":
        score = "👍 Buy"
    elif sma_signal == "Sell" and rsi_signal == "Overbought":
        score = "❌ Strong Sell"
    elif sma_signal == "Sell":
        score = "⚠️ Sell"
    else:
        score = "🤔 Hold"

    return sma_signal, score

def suggest_daily_investment(stock_list, budget, save_to_csv=True):
    suggestions = []
    for stock in stock_list:
        print(f"Analyzing {stock}...")
        try:
            data = fetch_stock_data(stock)
            if data.empty:
                print(f"No data for {stock}. Skipping...")
                continue

            signal, score = analyze_stock(data)
            current_price = data['Close'].iloc[-1]
            affordable_shares = int(budget // current_price)

            suggestions.append({
                "Stock": stock,
                "Signal": signal,
                "Trend Score": score,
                "Current Price": round(current_price, 2),
                "Affordable Shares": affordable_shares
            })

        except Exception as e:
            print(f"Error analyzing {stock}: {e}")
            suggestions.append({
                "Stock": stock,
                "Signal": "Error",
                "Trend Score": str(e),
                "Current Price": None,
                "Affordable Shares": 0
            })

    # Sort: Best to Worst
    sort_order = ["🔥 Strong Buy", "👍 Buy", "🤔 Hold", "⚠️ Sell", "❌ Strong Sell"]
    sorted_suggestions = sorted(suggestions, key=lambda x: sort_order.index(x["Trend Score"]) if x["Trend Score"] in sort_order else 5)

    if save_to_csv:
        df = pd.DataFrame(sorted_suggestions)
        df.to_csv(f"advanced_suggestions_{datetime.now().strftime('%Y%m%d')}.csv", index=False)
        print("\nSuggestions saved to CSV.")

    return sorted_suggestions

if __name__ == "__main__":
    try:
        stock_list = pd.read_csv("nse_stock_list.csv")['Symbol'].tolist()
    except FileNotFoundError:
        print("CSV not found. Using fallback list.")
        stock_list = ["RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS", "ICICIBANK.NS"]

    budget = 5000

    print(f"\nAdvanced Stock Analysis for {datetime.now().strftime('%Y-%m-%d')}...\n")
    results = suggest_daily_investment(stock_list, budget)

    print("\n🔎 Investment Suggestions:")
    for res in results:
        print(f"{res['Stock']}: {res['Trend Score']} | ₹{res['Current Price']} | Shares: {res['Affordable Shares']}")
